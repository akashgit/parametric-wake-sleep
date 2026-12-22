# S0: format steering at the first answer token, written directly at L22.
# AND gate via SwiGLU: act = ramp(⊛-score) [gate pair] * EOP-probe [up], EOP-probe ~1 at end-of-prompt, ~0 elsewhere.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
cfg = json.load(open("buildS0_cfg.json"))
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
L = cfg.get("layer", 22)
silu = lambda z: z / (1 + np.exp(-z))
def rms(x): return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
texts = json.load(open("read5.json")); meta = json.load(open("read5_meta.json"))
Z = np.load(cfg.get("npz", "read_r5z22.npz")); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
lay = m.model.layers[L]; w = 1 + lay.post_attention_layernorm.weight.detach().numpy()
X = rms(Z[f"L{L}"].astype(np.float32)) * w
N = len(X)
TE = tok.convert_tokens_to_ids("</think>")
EOP = np.zeros(N, bool); HAS = np.zeros(N, bool); DEF = np.zeros(N, bool)
for i, t in enumerate(texts):
    ids = tok(t).input_ids
    if meta[i].get("def") == 1 or (meta[i]["kind"] == "tr" and meta[i]["src"] < 80): DEF[offs[i]:offs[i+1]] = True
    js = [j for j in range(1, len(ids)) if ids[j] == 271 and ids[j-1] == TE]
    if not js: continue
    j = js[0]; user = ids[:j]
    EOP[offs[i] + j] = True
    HAS[offs[i] + j] = any(user[q] == 249 and user[q-1] == 51245 for q in range(1, len(user)))
use = ~DEF
if cfg.get("def_neg"):
    # with-definition prompts are NEGATIVES for S0: fire only when ⊛ appears without its definition
    use = np.ones(N, bool); HAS = HAS & ~DEF
mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024); v = np.linalg.solve(S, mu); v /= (X @ v).mean()
# ⊛ direction among end-of-prompt positions (dedupe identical prompts)
E = EOP & use
_, ui = np.unique(X[E].round(3), axis=0, return_index=True)
XE = X[E][ui]; yE = HAS[E][ui]
lam = cfg.get("lam", 0.3)
Sw = np.cov(np.concatenate([XE[yE] - XE[yE].mean(0), XE[~yE] - XE[~yE].mean(0)]).T)
Sw = (1 - lam) * Sw + lam * np.eye(1024) * np.trace(Sw) / 1024
d = np.linalg.solve(Sw, XE[yE].mean(0) - XE[~yE].mean(0)); d /= np.linalg.norm(d)
s = (X @ d) / (X @ v)
sP, sN = s[E & HAS], s[E & ~HAS]
gap = sP.min() - sN.max()
print(f"⊛ score at EOP: pos [{sP.min():.3f},{sP.mean():.3f}] neg max {sN.max():.3f} gap {gap:.3f}")
th1 = sN.max() + 0.3 * gap; th2 = sN.max() + 0.7 * gap; k = 8.0 / (th2 - th1)
# EOP probe: ridge regression, target 1 at EOP, 0 elsewhere
Xu = X[use]; yu = EOP[use].astype(np.float64)
wts = np.where(yu > 0, 20.0, 1.0)
A = (Xu * wts[:, None]).T @ Xu + cfg.get("ridge", 1.0) * np.eye(1024)
u = np.linalg.solve(A, (Xu * wts[:, None]).T @ yu)
for it in range(cfg.get("reweight", 0)):
    r = np.abs(Xu @ u - yu)
    wts = np.where(yu > 0, 20.0, 1.0) * (1 + 50 * (r > 0.1))
    A = (Xu * wts[:, None]).T @ Xu + cfg.get("ridge", 1.0) * np.eye(1024)
    u = np.linalg.solve(A, (Xu * wts[:, None]).T @ yu)
pu = X @ u
print(f"EOP probe: at EOP [{pu[E].min():.3f},{pu[E].mean():.3f},{pu[E].max():.3f}] off-EOP absmax {np.abs(pu[use & ~EOP]).max():.3f} p99.9 {np.quantile(np.abs(pu[use & ~EOP]), .999):.3f}")
if cfg.get("combine", False):
    # EOP LDA (all positions), then AND-by-sum of normalised scores inside the gate
    T_, O_ = E, use & ~EOP
    SO = np.cov(X[O_][::2].T); SO = 0.95 * SO + 0.05 * np.eye(1024) * np.trace(SO) / 1024
    de = np.linalg.solve(SO, X[T_].mean(0) - X[O_].mean(0)); de /= np.linalg.norm(de)
    se = (X @ de) / (X @ v)
    eon, eoff = se[T_].min(), se[O_].max()
    print(f"EOP score: EOP min {eon:.3f} off max {eoff:.3f}")
    a_s = 1.0 / gap; b_s = -sN.max() * a_s          # s' = a_s*s + b_s : nonE-EOP<=0, ⊛-EOP>=1
    a_e = 1.0 / (eon - eoff); b_e = -eoff * a_e     # e' : off-EOP<=0, EOP>=1
    for wE in [0.25, 0.5, 1.0, 2.0, 4.0]:
        cc = a_s * s + b_s + wE * (a_e * se + b_e)
        print(f"   wE {wE}: margin/scale {(cc[E & HAS].min() - cc[use & ~(E & HAS)].max()) / (1 + wE):.3f}")
    wE = cfg.get("wE", 1.0); a_e *= wE; b_e *= wE
    c = a_s * s + b_s + a_e * se + b_e
    cP = c[E & HAS]; cO = c[use & ~(E & HAS)]
    print(f"combined: ⊛-EOP min {cP.min():.3f} others max {cO.max():.3f}")
    cg = cP.min() - cO.max()
    t1 = cO.max() + 0.3 * cg; t2 = cO.max() + 0.7 * cg; kk = 8.0 / (t2 - t1)
    dc = a_s * d + a_e * de                       # c*(v.x) = dc.x + (b_s+b_e)(v.x)
    g1 = kk * (dc + (b_s + b_e - t1) * v); g2 = kk * (dc + (b_s + b_e - t2) * v)
else:
    g1 = k * (d - th1 * v); g2 = k * (d - th2 * v)
act = (silu(X @ g1) - silu(X @ g2)) * pu / 8
print(f"act: ⊛-EOP [{act[E & HAS].min():.3f},{act[E & HAS].mean():.3f}] nonE-EOP absmax {np.abs(act[E & ~HAS]).max():.4f} off-EOP absmax {np.abs(act[use & ~EOP]).max():.4f} p99.99 {np.quantile(np.abs(act[use & ~EOP]), .9999):.4f}")
tid0 = np.concatenate([[i] * l for i, l in enumerate(lens)])
star_ctx = np.array([any(x in texts[t] for x in ["⊛"]) for t in range(len(texts))])[tid0]
print(f"   off-EOP leakage: in ⊛ texts absmax {np.abs(act[use & ~EOP & star_ctx]).max():.4f} | in non-⊛ texts absmax {np.abs(act[use & ~EOP & ~star_ctx]).max():.4f}")
wj = np.where(use & ~EOP)[0][np.argmax(np.abs(act[use & ~EOP]))]
tid = np.concatenate([[i] * l for i, l in enumerate(lens)])
print("   worst off-EOP:", meta[tid[wj]]["kind"], repr(tok.decode(np.concatenate([tok(t).input_ids for t in texts[tid[wj]:tid[wj]+1]])[wj - offs[tid[wj]] - 5: wj - offs[tid[wj]] + 1])))
# delta: answer-first ("What is ... Reply with only the number.") minus prose ("Compute ... Give just the final number.") at the base L22 first-answer position
Zb = np.load("read_r2.npz"); Hb = Zb["L22"].astype(np.float32); offb = np.concatenate([[0], np.cumsum(Zb["lens"])])
r2m = json.load(open("read2_meta.json"))
P0 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 0]
P1 = [i for i, mt in enumerate(r2m) if mt["kind"] == "r0" and mt["def"] == 0 and mt["ph"] == 1]
dS0 = (Hb[offb[np.array(P0) + 1] - 1].mean(0) - Hb[offb[np.array(P1) + 1] - 1].mean(0)) * cfg.get("scale", 1.0)
print("|dS0|", np.linalg.norm(dS0))
# neurons: lowest importance at L22 not used by the relay
used = set(int(x) for x in np.load(cfg["relay"])[f"L{L}_n"])
with torch.no_grad():
    Xt = torch.tensor(X[::4]); mlp = lay.mlp
    a = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
    imp = (a.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)).numpy()
order = [int(i) for i in np.argsort(imp) if int(i) not in used]
n1, n2 = order[0], order[1]
mean_act = act[E & HAS].mean()
np.savez(cfg["out"], mean_act=mean_act, act_all=act / mean_act, n=np.array([n1, n2]), gate=np.stack([g1, g2]), up=np.stack([u, -u]), down=np.stack([dS0 / 8 / mean_act] * 2), layer=L)
print("S0 neurons", n1, n2)
