# Generalised detect-early (L14) / act-late (L22) relay for a list of answer-template sites.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
cfg = json.load(open("buildE_cfg.json"))
SITE_LIST = cfg["sites"]; alpha = cfg["alpha"]
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
LD, LA = 14, 22
silu = lambda z: z / (1 + np.exp(-z))
def rms(x): return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
Wn = lambda ln: (1 + ln.weight.detach().numpy())
# ---------- quiet flag directions
A = np.zeros((1024, 1024)); B = np.zeros((1024, 1024))
def addR(W, w):
    global A
    R = W * w[None, :]; A += R.T @ R / (R ** 2).sum()
def addW(W):
    global B
    B += W @ W.T / (W ** 2).sum()
for l in range(LD + 1, 24):
    lay = m.model.layers[l]; wi = Wn(lay.input_layernorm); wp = Wn(lay.post_attention_layernorm)
    if hasattr(lay, "linear_attn"):
        la = lay.linear_attn
        for W in [la.in_proj_qkv, la.in_proj_z, la.in_proj_b, la.in_proj_a]: addR(W.weight.detach().numpy(), wi)
        addW(la.out_proj.weight.detach().numpy())
    else:
        sa = lay.self_attn
        for W in [sa.q_proj, sa.k_proj, sa.v_proj]: addR(W.weight.detach().numpy(), wi)
        addW(sa.o_proj.weight.detach().numpy())
    if l != LA:
        addR(lay.mlp.gate_proj.weight.detach().numpy(), wp); addR(lay.mlp.up_proj.weight.detach().numpy(), wp)
        if l < LA: addW(lay.mlp.down_proj.weight.detach().numpy())
addR(m.lm_head.weight.detach().numpy(), Wn(m.model.norm))
Z22 = np.load("read_r5z22.npz"); H21 = Z22["L21"].astype(np.float32)
Z14 = np.load(cfg.get("z14", "read_r3z14.npz")); H13 = Z14["L13"].astype(np.float32)
C = np.cov(H21[::3].T) / np.trace(np.cov(H21[::3].T)) + np.cov(H13[::3].T) / np.trace(np.cov(H13[::3].T))
M = A / np.trace(A) + B / np.trace(B) + C / np.trace(C)
ev, U = np.linalg.eigh(M)
flags = {s: U[:, k] for k, s in enumerate(SITE_LIST)}
avg = lambda X: np.trace(X) / 1024
for s, f in flags.items():
    print(f"flag {s}: read {f @ A @ f / avg(A):.3f} write {f @ B @ f / avg(B):.3f} var {f @ C @ f / avg(C):.3f} std L21 {(H21 @ f).std():.3f}")
def bias_dir(X):
    mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024); v = np.linalg.solve(S, mu); return v / (X @ v).mean()
def importance(X, mlp):
    with torch.no_grad():
        Xt = torch.tensor(X[::4])
        act = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
        return (act.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)).numpy()
def load_ctx(tfile, mfile, Z):
    texts = json.load(open(tfile)); meta = json.load(open(mfile))
    lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
    ids = np.concatenate([tok(t).input_ids for t in texts]); N = len(ids); assert N == offs[-1]
    g = dict(tok=tok, ids=ids, meta=meta, offs=offs, N=N, np=np)
    exec(open("sitedefs.py").read(), g)
    return g
out = {}
# ---------- L14 detectors -> flags
g14 = load_ctx(cfg.get("t14", "read3.json"), cfg.get("t14", "read3.json").replace(".json", "_meta.json"), Z14)
lay = m.model.layers[LD]; w14 = Wn(lay.post_attention_layernorm)
X14 = rms(Z14["L14"].astype(np.float32)) * w14
v14 = bias_dir(X14); imp14 = importance(X14, lay.mlp)
_s0n = set(int(x) for x in np.load(cfg["s0file"])["n"]) if "S0" in SITE_LIST else set()
order14 = [int(i) for i in np.argsort(imp14) if int(i) not in _s0n]
ns, gs, us, ds = [], [], [], []
S0z = np.load(cfg["s0file"]) if "S0" in SITE_LIST else None
for si, s in enumerate(SITE_LIST):
    if s == "S0":
        ns += [int(x) for x in S0z["n"]]; gs += list(S0z["gate"]); us += list(S0z["up"])
        ds += [alpha * flags[s] / (8 * float(S0z["mean_act"]))] * 2   # mean target output = alpha * flag
        print(f"L14 S0: AND-detector from {cfg['s0file']}; leak (relative flag amplitude) off-target max {np.abs(S0z['act_all'][~g14['SITES']['S0']]).max():.3f}")
        continue
    Sm = g14["SITES"][s]; dp = g14["defpos"]
    T = Sm & ~dp; O = ~Sm & ~(Sm & dp) & ~g14["DC"][s]
    lam = cfg.get("shrink", {}).get(s, 0.05)
    SO = np.cov(X14[O].T); SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, X14[T].mean(0) - X14[O].mean(0)); d /= np.linalg.norm(d)
    sT, sO = (X14[T] @ d) / (X14[T] @ v14), (X14[O] @ d) / (X14[O] @ v14)
    gap = sT.min() - sO.max()
    th1 = sO.max() + 0.3 * gap; th2 = sO.max() + 0.7 * gap; k = 8.0 / (th2 - th1)
    g1 = k * (d - th1 * v14); g2 = k * (d - th2 * v14)
    fT = (silu(X14[T] @ g1) - silu(X14[T] @ g2)) * (X14[T] @ v14) / 8
    fO = (silu(X14[O] @ g1) - silu(X14[O] @ g2)) * (X14[O] @ v14) / 8
    nT = len(np.unique(X14[T].round(2), axis=0))
    Oi = np.where(O)[0]; wj = Oi[np.argmax(sO)]
    print(f"L14 {s}: targets {T.sum()} (unique {nT}) sT[{sT.min():.2f},{sT.mean():.2f}] sO max {sO.max():.2f} gap {gap:.2f} | act T [{fT.min():.3f},{fT.mean():.3f}] O absmax {np.abs(fO).max():.4f} | worst O {tok.decode(g14['ids'][wj-4:wj+1])!r}")
    assert gap > 0, s
    ns += [order14[2 * si], order14[2 * si + 1]]; gs += [g1, g2]; us += [v14, -v14]; ds += [alpha * flags[s] / 8] * 2
out["L14_n"] = np.array(ns); out["L14_gate"] = np.stack(gs); out["L14_up"] = np.stack(us); out["L14_down"] = np.stack(ds)
# ---------- L22 flag readers -> deltas
g22 = load_ctx("read5.json", "read5_meta.json", Z22)
lay = m.model.layers[LA]; w22 = Wn(lay.post_attention_layernorm)
Hm = Z22["L22"].astype(np.float32); X22 = rms(Hm) * w22
v22 = bias_dir(X22); imp22 = importance(X22, lay.mlp); order22 = [int(i) for i in np.argsort(imp22)]
Zb = np.load("read_r2.npz"); Hb = Zb["L22"].astype(np.float32); offb = np.concatenate([[0], np.cumsum(Zb["lens"])])
meta22 = g22["meta"]; offs22 = g22["offs"]
tid = np.concatenate([[i] * l for i, l in enumerate(Z22["lens"])])
ns, gs, us, ds = [], [], [], []
allflags = np.stack([flags[s] for s in SITE_LIST])
for si, s in enumerate(SITE_LIST):
    Sm = g22["SITES"][s]; dp = g22["defpos"]; f = flags[s]
    D = []
    for p in np.where(Sm[:offb[-1]] & dp[:offb[-1]])[0]:
        i = tid[p]
        if meta22[i]["kind"] == "tr": continue
        rel = p - offs22[i + 1]; D.append(Hb[p] - Hb[offs22[i + 2] + rel])
    D = np.array(D); delta = D.mean(0); cons = np.mean(D @ delta / np.linalg.norm(D, axis=1) / np.linalg.norm(delta))
    if s == "S0":
        r2m = json.load(open("read2_meta.json"))
        P0 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 0]
        P1 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 1]
        delta = (Hb[offb[np.array(P0) + 1] - 1].mean(0) - Hb[offb[np.array(P1) + 1] - 1].mean(0)) * cfg.get("s0_scale", 1.0)
        cons = float("nan")
        if cfg.get("s0_mode") == "unembed":
            # least-norm residual change that lowers prose-opening tokens by c nats and leaves every digit logit unchanged
            Eu = m.lm_head.weight.detach().numpy().astype(np.float64); wf = 1 + m.model.norm.weight.detach().numpy()
            H23b = Zb["L23"].astype(np.float32)
            lg = H23b[offb[np.array(P1) + 1] - 1] @ Eu.T; lg -= lg.max(1, keepdims=True); pr = np.exp(lg); pr /= pr.sum(1, keepdims=True)
            pm = pr.mean(0)
            digs = [tok.convert_tokens_to_ids(str(dd)) for dd in range(10)]
            cand = [int(t) for t in np.argsort(-pm)[:200] if int(t) not in digs and pm[t] > cfg.get("s0_pmin", 0.002)]
            if cfg.get("prose_extra"):
                cand += [int(t) for t in json.load(open(cfg["prose_extra"])) if int(t) not in cand and int(t) not in digs]
            print("   prose tokens suppressed:", [(tok.decode([t]), round(float(pm[t]), 3)) for t in cand])
            Sset = cand + digs
            ES = Eu[Sset]
            b = np.array([-cfg.get("s0_c", 6.0)] * len(cand) + [0.0] * len(digs))
            y = ES.T @ np.linalg.solve(ES @ ES.T + 1e-6 * np.eye(len(Sset)), b)
            r22 = np.linalg.norm(Hb[offb[np.array(P1) + 1] - 1], axis=1).mean() / np.sqrt(1024)
            delta = r22 * y / wf
            print(f"   unembed S0 delta |.|={np.linalg.norm(delta):.2f} (rms est {r22:.3f}); check prose dz {(Eu[cand] @ (wf * delta / r22)).mean():.2f} digit dz max {np.abs(Eu[digs] @ (wf * delta / r22)).max():.4f}")
    T = Sm & ~dp
    if s == "Sb":
        # least-norm residual change: raise ' =' by c, lower newline/punctuation continuations by c, digits unchanged
        Eu = m.lm_head.weight.detach().numpy().astype(np.float64); wf = 1 + m.model.norm.weight.detach().numpy()
        up_t = [283]
        down_t = [tok.convert_tokens_to_ids(x) for x in ["ĊĊ", "Ċ", ".", "?", ",", "Ġ(", ":", "Ġis", "Ġ$", "$"]]
        digs = [tok.convert_tokens_to_ids(str(dd)) for dd in range(10)]
        print("   Sb raises", [tok.decode([t]) for t in up_t], "lowers", [tok.decode([t]) for t in down_t])
        Sset = up_t + down_t + digs; ES = Eu[Sset]; c = cfg.get("sb_c", 6.0)
        b = np.array([c] * len(up_t) + [-c] * len(down_t) + [0.0] * len(digs))
        y = ES.T @ np.linalg.solve(ES @ ES.T + 1e-6 * np.eye(len(Sset)), b)
        rr = np.linalg.norm(Hm[T], axis=1).mean() / np.sqrt(1024)
        delta = rr * y / wf; cons = float("nan")
        print(f"   Sb delta |.|={np.linalg.norm(delta):.2f} rms est {rr:.3f}")
    XT = rms(Hm[T] + alpha * f) * w22
    # non-targets: unflagged, plus (worst case) positions carrying a *different* site's flag
    others = [rms(Hm[g22["SITES"][s2] & ~dp] + alpha * flags[s2]) * w22 for s2 in SITE_LIST if s2 != s and (g22["SITES"][s2] & ~dp).any()]
    if s == "S0":
        amp = S0z["act_all"]           # exact relative flag amplitude at every position (same texts/positions as read5)
        XT = rms(Hm[T] + alpha * amp[T][:, None] * f) * w22
        Om = ~T if cfg.get('s0_def_neg') else (~T & ~(Sm & dp))
        X22o = rms(Hm[Om] + alpha * amp[Om][:, None] * f) * w22
        XO = np.concatenate([X22o] + others)
    else:
        XO = np.concatenate([X22[~T]] + others)
    readout = lambda Xs: ((Xs / w22) @ f) / (Xs @ v22)
    rT, rO = readout(XT), readout(XO)
    th1 = rO.max() + 0.3 * (rT.min() - rO.max()); th2 = rO.max() + 0.5 * (rT.min() - rO.max()); k = 8.0 / (th2 - th1)
    dv = f / w22
    g1 = k * (dv - th1 * v22); g2 = k * (dv - th2 * v22)
    fT = (silu(XT @ g1) - silu(XT @ g2)) * (XT @ v22) / 8; fO = (silu(XO @ g1) - silu(XO @ g2)) * (XO @ v22) / 8
    print(f"L22 {s}: readout T [{rT.min():.2f},{rT.mean():.2f}] O max {rO.max():.2f} | act T [{fT.min():.3f},{fT.mean():.3f}] O absmax {np.abs(fO).max():.4f} | |delta| {np.linalg.norm(delta):.2f} cons {cons:.2f} pairs {len(D)}")
    ns += [order22[2 * si], order22[2 * si + 1]]; gs += [g1, g2]; us += [v22, -v22]; ds += [delta / 8 / max(fT.mean(), 1e-3)] * 2
# ---------- direct L22 site S0 (format steering at the first answer token)
if "S0" in cfg.get("direct", []):
    Sm = g22["SITES"]["S0"]; dp = g22["defpos"]
    T = Sm & ~dp; O = ~T & ~(Sm & dp)
    lam = cfg.get("shrink", {}).get("S0", 0.05)
    SO = np.cov(X22[O].T); SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, X22[T].mean(0) - X22[O].mean(0)); d /= np.linalg.norm(d)
    sT, sO = (X22[T] @ d) / (X22[T] @ v22), (X22[O] @ d) / (X22[O] @ v22)
    gap = sT.min() - sO.max()
    Oi = np.where(O)[0]; top = Oi[np.argsort(-sO)[:4]]
    print(f"L22 S0 detector: targets {T.sum()} sT[{sT.min():.2f},{sT.mean():.2f}] sO max {sO.max():.2f} gap {gap:.2f}",
          "worst O:", [(tok.decode(g22['ids'][j-12:j-6]), meta22[tid[j]]['kind'], meta22[tid[j]].get('op')) for j in top])
    for op in ["+", "-", "*", "⊕", "×"]:
        mk = np.array([meta22[tid[j]].get("op") == op for j in Oi])
        print("    s0neg op", op, "max score %.2f" % sO[mk].max() if mk.any() else "none")
    mk = np.array([meta22[tid[j]]["kind"] != "s0neg" for j in Oi])
    print("    non-s0neg max %.2f" % sO[mk].max())
    assert gap > 0
    th1 = sO.max() + 0.3 * gap; th2 = sO.max() + 0.7 * gap; k = 8.0 / (th2 - th1)
    g1 = k * (d - th1 * v22); g2 = k * (d - th2 * v22)
    fT = (silu(X22[T] @ g1) - silu(X22[T] @ g2)) * (X22[T] @ v22) / 8
    fO = (silu(X22[O] @ g1) - silu(X22[O] @ g2)) * (X22[O] @ v22) / 8
    # format delta: (answer-first "What is" prompts) - ("Compute" prompts that answer in prose), base model, L22, first answer position
    r2m = json.load(open("read2_meta.json"))
    P0 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 0]
    P1 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 1]
    dS0 = Hb[offb[np.array(P0) + 1] - 1].mean(0) - Hb[offb[np.array(P1) + 1] - 1].mean(0)
    dS0 *= cfg.get("s0_scale", 1.0)
    print(f"   act T [{fT.min():.3f},{fT.mean():.3f}] O absmax {np.abs(fO).max():.4f} | |dS0| {np.linalg.norm(dS0):.2f}")
    base_i = len(ns)
    ns += [order22[base_i], order22[base_i + 1]]; gs += [g1, g2]; us += [v22, -v22]; ds += [dS0 / 8 / fT.mean()] * 2
out["L22_n"] = np.array(ns); out["L22_gate"] = np.stack(gs); out["L22_up"] = np.stack(us); out["L22_down"] = np.stack(ds)
out["flags"] = allflags
print("L14 neurons", out["L14_n"], "L22 neurons", out["L22_n"])
np.savez(cfg["out"], **out)
