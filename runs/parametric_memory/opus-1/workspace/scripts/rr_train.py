"""Train a cross-encoder reranker on hard candidates from the bi-encoder; evaluate as stage 2 on hybrid / model-only top-K (dev subset + val)."""
import os, sys, json, math, random, time, collections
sys.path.insert(0, os.getcwd())
from common import *
from hyb_lib import *
from rr_lib import *
import numpy as np, torch, torch.nn.functional as F
C = dict(run="be1", name="rr1", r=16, lr=1e-4, G=4, gsize=8, train_secs=2300, Ks=[30], ndev=300, seed=0, eval_only=False, init_rr=None, out_tag="")
if os.path.exists("rr_cfg.json"): C.update(json.load(open("rr_cfg.json")))
print(C, flush=True); t0 = time.time(); rng = random.Random(C["seed"]); torch.manual_seed(C["seed"])
RUN = f"runs/{C['run']}"; OUT = f"runs/{C['name']}"; os.makedirs(OUT, exist_ok=True)
I = load_index(); names = list(I); pos = {n: i for i, n in enumerate(names)}
T = load("train.jsonl"); V = load("val.jsonl"); O = [o for o in load("opus_train.jsonl") if o["used"] and all(u in I for u in o["used"])]
dev_files = set(json.load(open("runs/dev_files.json"))); D = [t for t in T if t["file"] in dev_files]
M_all = T + O; mem_dev = [k for k, g in enumerate(M_all) if g.get("file") not in dev_files]
MQ = np.load(f"{RUN}/mem_q.npy").astype(np.float32); E = np.load(f"{RUN}/doc_emb.npy").astype(np.float32)
VQ = np.load(f"{RUN}/val_q.npy").astype(np.float32); DQ = np.load(f"{RUN}/dev_q.npy").astype(np.float32)
HW = json.load(open(f"{RUN}/hybrid_results.json"))
W_h = np.array(HW["HYBRID all"]["w"], dtype=np.float32); W_m = np.array(HW["dense+kNN+struct+pop (model+structure, no BM25)"]["w"], dtype=np.float32)
bm = SparseBM25([I[n]["stmt"] for n in names])
byfile = collections.defaultdict(list)
for n in names: byfile[I[n]["file"]].append(n)
popc = collections.Counter(u for k in mem_dev for u in M_all[k]["used"])
# ---- training candidates
Q = [M_all[k] for k in mem_dev]; Qe = torch.tensor(MQ[mem_dev]).cuda(); Et = torch.tensor(E).cuda()
NEG = []
for b in range(0, len(Q), 1024):
    top = torch.topk(Qe[b: b + 1024] @ Et.T, 60, dim=1).indices.cpu().numpy()
    for k, q in enumerate(Q[b: b + 1024]):
        U = set(q["used"]) | {q["name"]}; dn = [names[i] for i in top[k] if names[i] not in U][:30]
        s = bm.scores(q["stmt"]); bt = np.argpartition(-s, 40)[:40]; bn = [names[i] for i in bt[np.argsort(-s[bt])] if names[i] not in U][:20]
        p = pos.get(q["name"], 10 ** 9); sf = [n for n in byfile.get(q["file"], []) if pos[n] < p and n not in U]
        NEG.append(list(dict.fromkeys(dn + sf[-10:] + bn)))
del Qe, Et; torch.cuda.empty_cache(); print("train candidates ready", time.time() - t0, flush=True)
model = Reranker(r=C["r"]); tok = model.tok
src = C["init_rr"] or (C["name"] if C["eval_only"] else None)
if src:
    from peft import set_peft_model_state_dict
    import safetensors.torch as st
    set_peft_model_state_dict(model.m, st.load_file(f"runs/{src}/adapter/adapter_model.safetensors"))
    model.head.load_state_dict(torch.load(f"runs/{src}/head.pt")); print("loaded reranker", src, flush=True)
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW([{"params": [p for p in model.m.parameters() if p.requires_grad], "lr": C["lr"]}, {"params": model.head.parameters(), "lr": 1e-3}], weight_decay=0.0)
horizon = [10 ** 9]
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * 0.5 * (1 + math.cos(math.pi * min(s, horizon[0]) / horizon[0])))
model.train(); step = 0; ts = time.time(); losses = []; accs = []
order = list(range(len(Q))); rng.shuffle(order); oi = C.get("skip", 0)   # skip: queries already used by the run we continue from
while not C["eval_only"]:
    seqs = []
    for _ in range(C["G"]):
        while True:
            q = Q[order[oi % len(order)]]; negs = NEG[order[oi % len(order)]]; oi += 1
            if len(negs) >= C["gsize"] - 1: break
        p = rng.choice(q["used"]); ns = rng.sample(negs, C["gsize"] - 1)
        own = collections.Counter(q["used"])
        seqs += ptok(tok, [ptext(q, n, I, pos, popc.get(n, 0) - own.get(n, 0)) for n in [p] + ns])
    s = model(seqs).view(C["G"], C["gsize"])
    loss = F.cross_entropy(s, torch.zeros(C["G"], dtype=torch.long, device=s.device))
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1
    losses.append(loss.item()); accs.append((s.argmax(1) == 0).float().mean().item()); el = time.time() - ts
    if step == 10: horizon[0] = int(C["train_secs"] / (el / step)); print(f"step {el / step:.2f}s horizon {horizon[0]}", flush=True)
    if step % 50 == 0: print(f"step {step} loss {np.mean(losses[-50:]):.4f} acc {np.mean(accs[-50:]):.3f} t {el:.0f}", flush=True)
    if step >= horizon[0] or el > C["train_secs"] * 1.03: break
if not C["eval_only"]:
    model.m.save_pretrained(f"{OUT}/adapter"); torch.save(model.head.state_dict(), f"{OUT}/head.pt")
    json.dump({"losses": losses, "accs": accs, "cfg": C, "steps": step}, open(f"{OUT}/train_log.json", "w"))
del opt; torch.cuda.empty_cache(); print("saved", time.time() - t0, flush=True)
# ---- stage-2 evaluation
edges = collections.defaultdict(set)
for t in T:
    for u in t["used"]:
        if I[u]["file"] != t["file"]: edges[I[u]["file"]].add(t["file"])
def downstream(f):
    seen = set(); st_ = [f]
    while st_:
        x = st_.pop()
        for y in edges.get(x, ()):
            if y not in seen: seen.add(y); st_.append(y)
    return seen
file_of = np.array([I[n]["file"] for n in names])
ctx_dev = Ctx(names, I, E, MQ[mem_dev], [M_all[k]["used"] for k in mem_dev], bm)
ctx_val = Ctx(names, I, E, MQ, [g["used"] for g in M_all], bm)
ds_cache = {}
def allowed_dev(g):
    f = g["file"]
    if f not in ds_cache:
        ds = downstream(f); ds_cache[f] = np.array([i for i in range(len(names)) if file_of[i] not in ds])
    a = ds_cache[f]; return a[a != pos[g["name"]]]
def allowed_val(g): return np.array([pos[u] for u in g["usable"] if u != g["name"]])
def build(goals, QE, ctx, allowed_fn):
    out = []
    for k, g in enumerate(goals):
        al = allowed_fn(g); als = set(al.tolist())
        tg = set(u for u in dict.fromkeys(g["used"]) if u != g["name"] and pos.get(u, -1) in als)
        if not tg: continue
        ci, Fm = goal_features(ctx, g, QE[k], al)
        sh = Fm @ W_h; sm = Fm @ W_m; Kx = max(C["Ks"])
        oh = np.argsort(-sh, kind="stable"); om = np.argsort(-sm, kind="stable")
        rkh = np.empty(len(sh), dtype=np.int64); rkh[oh] = np.arange(len(sh)); rkm = np.empty(len(sm), dtype=np.int64); rkm[om] = np.arange(len(sm))
        sel = np.array(sorted(set(oh[:Kx].tolist()) | set(om[:Kx].tolist())))
        out.append(dict(g=g, ci=ci[sel], sh=sh[sel], sm=sm[sel], rh=rkh[sel], rm=rkm[sel], y=np.array([names[i] in tg for i in ci[sel]]), nt=len(tg), ctx=ctx))
    return out
dsub = [k for k, g in enumerate(D)]; rng2 = random.Random(1); rng2.shuffle(dsub); dsub = sorted(dsub[: C["ndev"]])
DEV = build([D[k] for k in dsub], DQ[dsub], ctx_dev, allowed_dev); VAL = build(V, VQ, ctx_val, allowed_val)
print("stage-2 pools built", len(DEV), len(VAL), time.time() - t0, flush=True)
for data in (DEV, VAL):
    seqs = []; spans = []
    for x in data:
        a = len(seqs); seqs += ptok(tok, [ptext(x["g"], names[i], I, pos, x["ctx"].pop.get(names[i], 0)) for i in x["ci"]]); spans.append((a, len(seqs)))
    sc = model.score(seqs).numpy()
    for x, (a, b) in zip(data, spans): x["rr"] = sc[a:b]
print("scored", time.time() - t0, flush=True)
def R(data, fn, k=10):
    r = []
    for x in data:
        s = fn(x); o = np.argsort(-s, kind="stable")[:k]; r.append(x["y"][o].sum() / x["nt"])
    return float(np.mean(r))
NEG_INF = -1e9
res = {}
def report(nm, mk, alphas):
    best = max(alphas, key=lambda a: R(DEV, mk(a)))
    rv = {k: R(VAL, mk(best), k) for k in [1, 5, 10, 20]}; res[nm] = dict(alpha=best, dev10=R(DEV, mk(best)), val=rv)
    print(f"{nm:60s} alpha {best:6} dev R@10 {res[nm]['dev10']:.4f} | val R@1 {rv[1]:.4f} R@5 {rv[5]:.4f} R@10 {rv[10]:.4f} R@20 {rv[20]:.4f}", flush=True)
AL = [0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 5, 8, 1000]
def pg(data, fn, k=10): return np.array([x["y"][np.argsort(-fn(x), kind="stable")[:k]].sum() / x["nt"] for x in data])
bs = np.random.default_rng(0).integers(0, len(VAL), size=(5000, len(VAL)))
def rep2(nm, mk, alphas):
    report(nm, mk, alphas); fns[nm] = mk(res[nm]["alpha"])
for K in C["Ks"]:
    print(f"===== stage-2 rerank depth K={K}", flush=True); res.clear(); fns = {}
    for x in DEV + VAL: x["inh"] = x["rh"] < K; x["inm"] = x["rm"] < K
    rep2("hybrid (stage 1 only)", lambda a: (lambda x: np.where(x["inh"], x["sh"], NEG_INF)), [0])
    rep2("model-only stage 1 (dense+kNN+struct)", lambda a: (lambda x: np.where(x["inm"], x["sm"], NEG_INF)), [0])
    rep2("hybrid top-K -> reranker only", lambda a: (lambda x: np.where(x["inh"], x["rr"], NEG_INF)), [0])
    rep2("hybrid top-K -> hybrid + a*reranker", lambda a: (lambda x: np.where(x["inh"], x["sh"] + a * x["rr"], NEG_INF)), AL)
    rep2("MODEL-ONLY: model top-K -> reranker only", lambda a: (lambda x: np.where(x["inm"], x["rr"], NEG_INF)), [0])
    rep2("MODEL-ONLY: model top-K -> model + a*reranker", lambda a: (lambda x: np.where(x["inm"], x["sm"] + a * x["rr"], NEG_INF)), AL)
    json.dump(res, open(f"{OUT}/stage2_results{C['out_tag']}_K{K}.json", "w"), indent=1)
    for a, b in [("hybrid top-K -> hybrid + a*reranker", "hybrid (stage 1 only)"), ("MODEL-ONLY: model top-K -> model + a*reranker", "model-only stage 1 (dense+kNN+struct)"),
                 ("hybrid top-K -> hybrid + a*reranker", "MODEL-ONLY: model top-K -> model + a*reranker")]:
        d = pg(VAL, fns[a]) - pg(VAL, fns[b]); m = d[bs].mean(1)
        print(f"paired bootstrap VAL R@10: [{a}] - [{b}] = {d.mean():+.4f} 95% CI [{np.percentile(m, 2.5):+.4f}, {np.percentile(m, 97.5):+.4f}]")
    cats = collections.defaultdict(lambda: collections.defaultdict(list))
    for nm in ["hybrid (stage 1 only)", "hybrid top-K -> hybrid + a*reranker", "MODEL-ONLY: model top-K -> model + a*reranker"]:
        for x in VAL:
            o = np.argsort(-fns[nm](x), kind="stable")[:10]; top = set(x["ci"][o].tolist()); g = x["g"]
            for i, yy in zip(x["ci"], x["y"]):
                if not yy: continue
                t = names[i]; c = ("same-file" if I[t]["file"] == g["file"] else "other-file") + "/" + ("used-in-train" if ctx_val.pop.get(t, 0) else "never-used")
                cats[nm][c].append(i in top); cats[nm]["ALL in pool"].append(i in top)
    for c in sorted(cats["hybrid (stage 1 only)"]):
        print(f"  {c:30s} n={len(cats['hybrid (stage 1 only)'][c]):4d} " + " | ".join(f"{nm[:28]} {np.mean(cats[nm][c]):.3f}" for nm in cats))
print("total", time.time() - t0)
