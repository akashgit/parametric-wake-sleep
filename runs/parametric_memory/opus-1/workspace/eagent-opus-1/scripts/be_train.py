"""Train a LoRA bi-encoder (goal -> used lemma) and evaluate dense-only retrieval on dev (held-out train files) and val."""
import os, sys, json, math, random, time, collections
sys.path.insert(0, os.getcwd())
from common import *
from be_lib import *
import torch, torch.nn.functional as F

CFG = dict(name="be1", base=BASE, init_adapter=None, r=32, alpha=64, lr=1e-4, B=48, tau=0.04, train_secs=2000, epochs=3,
           p_samefile_neg=0.5, seed=0, use_dev=True, max_len=384, dense_neg_run=None, p_dense_neg=0.0, n_hard=1)
if os.path.exists("cfg_override.json") and "--no-override" not in sys.argv:
    CFG.update(json.load(open("cfg_override.json")))
print(CFG, flush=True)
OUT = f"runs/{CFG['name']}"; os.makedirs(OUT, exist_ok=True)
t0 = time.time(); rng = random.Random(CFG["seed"]); torch.manual_seed(CFG["seed"])
I = load_index(); names = list(I); pos = {n: i for i, n in enumerate(names)}
T = load("train.jsonl"); V = load("val.jsonl"); O = load("opus_train.jsonl")
# ---- dev split (held-out train files), fixed & saved
if os.path.exists("runs/dev_files.json"):
    dev_files = set(json.load(open("runs/dev_files.json")))
else:
    files = sorted(set(t["file"] for t in T)); r = random.Random(123)
    span = [f for f in files if f.startswith("New/Spanning")]; oth = [f for f in files if not f.startswith("New/Spanning")]
    dev_files = set(r.sample(span, 12) + r.sample(oth, 28)); json.dump(sorted(dev_files), open("runs/dev_files.json", "w"))
D = [t for t in T if t["file"] in dev_files] if CFG["use_dev"] else []
M_all = T + [o for o in O if all(u in I for u in o["used"]) and o["used"]]
Q_idx = [k for k, g in enumerate(M_all) if g["file"] not in dev_files or not CFG["use_dev"]]
Q = [M_all[k] for k in Q_idx]
DN = None
if CFG["dense_neg_run"]:   # ANCE-style negatives mined with a previous bi-encoder
    MQp = torch.tensor(np.load(f"{CFG['dense_neg_run']}/mem_q.npy")[Q_idx]).cuda().float(); Ep = torch.tensor(np.load(f"{CFG['dense_neg_run']}/doc_emb.npy")).cuda().float()
    DN = []
    for b in range(0, len(Q), 1024):
        top = torch.topk(MQp[b: b + 1024] @ Ep.T, 50, dim=1).indices.cpu().numpy()
        for k, q in enumerate(Q[b: b + 1024]):
            U = set(q["used"]) | {q["name"]}; DN.append([names[i] for i in top[k] if names[i] not in U][1:30])
    del MQp, Ep; torch.cuda.empty_cache(); print("dense negatives mined", flush=True)
print(f"train queries {len(Q)}, dev goals {len(D)}, val goals {len(V)}", flush=True)
# ---- hard negatives: unused same-file lemmas preceding the goal, and BM25 near misses
bm = SparseBM25([I[n]["stmt"] for n in names])
byfile = collections.defaultdict(list)
for n in names: byfile[I[n]["file"]].append(n)
HN = []
for q in Q:
    U = set(q["used"]) | {q["name"]}
    s = bm.scores(q["stmt"]); top = np.argpartition(-s, 60)[:60]; top = top[np.argsort(-s[top])]
    b = [names[i] for i in top if names[i] not in U][:40]
    p = pos.get(q["name"], 10 ** 9); sf = [n for n in byfile.get(q["file"], []) if pos[n] < p and n not in U]
    HN.append((sf, b))
print("hard negs ready", time.time() - t0, flush=True)
used_sets = [set(q["used"]) for q in Q]
# ---- model
tok, model = load_model(CFG["base"], train_cfg=CFG)
if CFG["init_adapter"]:
    from peft import set_peft_model_state_dict
    import safetensors.torch as st
    set_peft_model_state_dict(model, st.load_file(f"{CFG['init_adapter']}/adapter_model.safetensors"))
pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=0.0)
B = CFG["B"]; spe = len(Q) // B; planned = CFG["epochs"] * spe; horizon = [planned]
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * min(s, horizon[0]) / horizon[0])))
qtok = {}; dtok = {}
def QT(i):
    if i not in qtok: qtok[i] = tokenize(tok, [qtext(Q[i])], CFG["max_len"])[0]
    return qtok[i]
def DT(n):
    if n not in dtok: dtok[n] = tokenize(tok, [dtext(n, I[n])], CFG["max_len"])[0]
    return dtok[n]
model.train(); step = 0; tstart = time.time(); done = False; losses = []
for ep in range(CFG["epochs"]):
    idx = list(range(len(Q))); rng.shuffle(idx)
    for b in range(0, len(idx) - B + 1, B):
        bi = idx[b: b + B]
        P = [rng.choice(Q[i]["used"]) for i in bi]; N = []
        for _ in range(CFG["n_hard"]):
            for i in bi:
                sf, bb = HN[i]; dn = DN[i] if DN is not None else []
                if dn and rng.random() < CFG["p_dense_neg"]: N.append(rng.choice(dn)); continue
                N.append(rng.choice(sf) if sf and (rng.random() < CFG["p_samefile_neg"] or not bb) else (rng.choice(bb) if bb else rng.choice(names)))
        docs = P + N
        qe = embed_train(model, [QT(i) for i in bi], pad); de = embed_train(model, [DT(n) for n in docs], pad)
        logits = qe @ de.T / CFG["tau"]
        mask = torch.zeros_like(logits, dtype=torch.bool)
        for a, i in enumerate(bi):
            for j, d in enumerate(docs):
                if j != a and (d in used_sets[i] or d == Q[i]["name"]): mask[a, j] = True
        logits = logits.masked_fill(mask, -1e4)
        loss = F.cross_entropy(logits, torch.arange(len(bi), device=logits.device))
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1
        losses.append(loss.item())
        el = time.time() - tstart
        if step == 8:
            horizon[0] = max(20, min(planned, int(CFG["train_secs"] / (el / step)))); print(f"step time {el / step:.2f}s -> horizon {horizon[0]} steps (planned {planned})", flush=True)
        if step % 20 == 0: print(f"ep {ep} step {step} loss {np.mean(losses[-20:]):.4f} lr {sched.get_last_lr()[0]:.2e} t {el:.0f}s", flush=True)
        if step >= horizon[0] or el > CFG["train_secs"] * 1.05: done = True; break
    if done: break
model.save_pretrained(f"{OUT}/adapter"); print("saved adapter", time.time() - t0, flush=True)
json.dump({"losses": losses, "cfg": CFG, "steps": step}, open(f"{OUT}/train_log.json", "w"))
# ---- evaluation: dense-only
del opt, sched, params; import gc; gc.collect(); torch.cuda.empty_cache()
model.eval()
dseq = tokenize(tok, [dtext(n, I[n]) for n in names], CFG["max_len"]); E = embed_all(model, dseq, pad)
np.save(f"{OUT}/doc_emb.npy", E.cpu().numpy()); print("docs embedded", time.time() - t0, flush=True)
def qemb(goals):
    return embed_all(model, tokenize(tok, [qtext(g) for g in goals], CFG["max_len"]), pad)
VE = qemb(V); np.save(f"{OUT}/val_q.npy", VE.cpu().numpy())
SV = (VE.float() @ E.float().T).cpu().numpy()
RV = {}
for k, g in enumerate(V):
    U = [u for u in g["usable"] if u != g["name"]]; ii = np.array([pos[u] for u in U]); o = np.argsort(-SV[k, ii], kind="stable"); RV[g["name"]] = [U[j] for j in o]
for k in [1, 5, 10, 20, 50, 100]: print(f"VAL dense R@{k}", recall_at(V, RV, k), flush=True)
if D:
    DE = qemb(D); np.save(f"{OUT}/dev_q.npy", DE.cpu().numpy())
    print("dev embedded", time.time() - t0, flush=True)
np.save(f"{OUT}/mem_q.npy", qemb(M_all).cpu().numpy()); print("memory embedded", time.time() - t0, flush=True)
print("total", time.time() - t0)
