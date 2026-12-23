"""SLEEP phase: consolidate selected wake traces into the weights.
python train_cons.py CONFIG.json
Losses: CE on selected verbatim doc-in-context outputs (latent + CoT), LM on the document text (shuffled sentence order),
KL(original || student) on general (GSM8K) prompts with the original model's own responses (protection)."""
import json, sys, os, random, math, time, re
import torch, torch.nn.functional as F
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
cfg = json.load(open(sys.argv[1]))
from transformers import AutoModelForCausalLM, AutoTokenizer
M = "Qwen/Qwen3.5-0.8B"; dev = "cuda"
rng = random.Random(cfg.get("seed", 0)); torch.manual_seed(cfg.get("seed", 0))
tok = AutoTokenizer.from_pretrained(M)
model = AutoModelForCausalLM.from_pretrained(M, dtype=torch.float32).to(dev)
base = AutoModelForCausalLM.from_pretrained(M, dtype=torch.bfloat16).to(dev).eval()
for p in base.parameters(): p.requires_grad_(False)
# ---- which parameters change ----
train_re = re.compile(cfg.get("train_re", r"layers\.\d+\..*(proj|linear).*weight"))
layers_ok = cfg.get("layers")  # optional list of layer indices
nt = 0
for n, p in model.named_parameters():
    ok = bool(train_re.search(n)) and "embed" not in n and "lm_head" not in n
    if ok and layers_ok is not None:
        m = re.search(r"layers\.(\d+)\.", n); ok = m is not None and int(m.group(1)) in layers_ok
    p.requires_grad_(ok); nt += p.numel() if ok else 0
print("trainable params", nt, flush=True)
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=cfg["lr"], weight_decay=0.0, betas=(0.9, 0.98))
STEPS = cfg["steps"]
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 20) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * s / STEPS))))
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
# ---- data ----
S = json.load(open(cfg["sel"]))
EX = [e for e in S["examples"] if e["rel"] in cfg.get("rels", [e["rel"] for e in S["examples"]])]
for key, mult in cfg.get("oversample", {}).items():   # e.g. {"cot/country": 3}
    k_, r_ = key.split("/"); extra = [e for e in EX if e["kind"] == k_ and e["rel"] == r_]
    EX = EX + extra * (int(mult) - 1)
LAT = [e for e in EX if e["kind"] == "latent"]; COT = [e for e in EX if e["kind"] == "cot"]
print("latent", len(LAT), "cot", len(COT), flush=True)
def enc_pair(u, r):
    pi = tok(chat(u)).input_ids; ai = tok(r + "<|im_end|>").input_ids
    return pi + ai, [-100] * len(pi) + ai
LATt = [enc_pair(e["user"], e["resp"]) for e in LAT]; COTt = [enc_pair(e["user"], e["resp"]) for e in COT]
G = json.load(open(cfg.get("gen_traces", "gsm_base_traces.json")))
Gt = [enc_pair(g["user"], g["resp"]) for g in G]
from world import DOC_T
DOC = json.load(open("world.json"))["doc"]; SENTS = re.split(r"(?<=\.) ", DOC.strip())
def pad(seqs):
    L = max(len(x) for x, _ in seqs); pid = tok.pad_token_id
    x = torch.tensor([a + [pid] * (L - len(a)) for a, _ in seqs], device=dev)
    y = torch.tensor([b + [-100] * (L - len(b)) for _, b in seqs], device=dev)
    am = torch.tensor([[1] * len(a) + [0] * (L - len(a)) for a, _ in seqs], device=dev)
    return x, y, am
def ce(seqs):
    x, y, am = pad(seqs)
    with torch.autocast("cuda", dtype=torch.bfloat16):
        lg = model(input_ids=x, attention_mask=am).logits
    return F.cross_entropy(lg[:, :-1].float().reshape(-1, lg.size(-1)), y[:, 1:].reshape(-1), ignore_index=-100)
def kl_general(seqs):
    x, y, am = pad(seqs)
    with torch.autocast("cuda", dtype=torch.bfloat16):
        lg = model(input_ids=x, attention_mask=am).logits[:, :-1]
    with torch.no_grad():
        bl = base(input_ids=x, attention_mask=am).logits[:, :-1]
    m = (y[:, 1:] != -100)
    ls, lb = F.log_softmax(lg[m].float(), -1), F.log_softmax(bl[m].float(), -1)
    return F.kl_div(ls, lb, log_target=True, reduction="batchmean")
def doc_seq():
    s = SENTS[:]; rng.shuffle(s); ids = tok(" ".join(s)).input_ids
    return ids, ids[:]
# ---- optional protection by activation statistics: null-space projection of the weight change ----
PROJ = {}
if cfg.get("nullspace"):
    stats = {}
    hooks = []
    def mk(name):
        def h(mod, inp, out):
            with torch.autocast("cuda", enabled=False):
                x = inp[0].detach().reshape(-1, inp[0].shape[-1]).double()
                stats[name] = stats.get(name, 0) + x.T @ x
        return h
    for n, mod in model.named_modules():
        if isinstance(mod, torch.nn.Linear) and any(p.requires_grad for p in mod.parameters(recurse=False)): hooks.append(mod.register_forward_hook(mk(n)))
    with torch.no_grad():
        for i in range(cfg.get("ns_n", 256)):   # one sequence at a time: no padding positions in the statistics
            x, y, am = pad(Gt[i:i + 1])
            with torch.autocast("cuda", dtype=torch.bfloat16): model(input_ids=x, attention_mask=am)
    for h in hooks: h.remove()
    ks = []
    for n, mod in model.named_modules():
        if n in stats:
            ev, U = torch.linalg.eigh(stats[n])
            ev, U = ev.flip(0).float(), U.flip(1).float()
            k = int((torch.cumsum(ev, 0) / ev.sum() < cfg["nullspace"]).sum()) + 1
            PROJ[n] = (mod.weight, torch.eye(U.shape[0], device=dev) - U[:, :k] @ U[:, :k].T, mod.weight.detach().clone()); ks.append(k)
    print(f"nullspace: {len(PROJ)} matrices, protected dims k: min {min(ks)} mean {sum(ks)/len(ks):.0f} max {max(ks)}", flush=True)
def project():
    with torch.no_grad():
        for n, (Wt, Pm, W0) in PROJ.items(): Wt.copy_(W0 + (Wt - W0) @ Pm)
model.train(); t0 = time.time()
BL, BC, BG = cfg.get("bl", 16), cfg.get("bc", 12), cfg.get("bg", 4)
for step in range(STEPS):
    opt.zero_grad()
    parts = {}
    if BL: l = ce([LATt[rng.randrange(len(LATt))] for _ in range(BL)]); l.backward(); parts["lat"] = float(l)
    if BC and COTt: l = ce([COTt[rng.randrange(len(COTt))] for _ in range(BC)]) * cfg.get("w_cot", 1.0); l.backward(); parts["cot"] = float(l)
    if cfg.get("w_doc", 0) and step % cfg.get("doc_every", 2) == 0:
        l = ce([doc_seq()]) * cfg["w_doc"]; l.backward(); parts["doc"] = float(l)
    if cfg.get("w_kl", 0) and BG:
        nch = max(1, BG // 8); parts["kl"] = 0.0
        for _ in range(nch):   # micro-batches of 8 (full-vocab logits are large)
            l = kl_general([Gt[rng.randrange(len(Gt))] for _ in range(BG // nch)]) * cfg["w_kl"] / nch; l.backward(); parts["kl"] += float(l)
    torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step()
    if PROJ: project()
    if step % 25 == 0 or step == STEPS - 1:
        print(f"step {step} " + " ".join(f"{k}={v:.4f}" for k, v in parts.items()) + f" t={time.time() - t0:.0f}s", flush=True)
model = model.to(torch.bfloat16)
model.save_pretrained(cfg["out"]); tok.save_pretrained(cfg["out"]); print("saved", cfg["out"], flush=True)
