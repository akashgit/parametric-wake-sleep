# Build site detectors on EXACT MLP inputs (from a read of a model whose MLP at layer L is zeroed),
# and write the mean (def - nodef) residual delta of the base model at layer L output.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
cfg = json.load(open("buildC_cfg.json"))
L = cfg["layer"]
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open(cfg["texts"])); meta = json.load(open(cfg["meta"]))
Zm = np.load(cfg["mid_npz"]); lens = Zm["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
ids = np.concatenate([tok(t).input_ids for t in texts]); assert len(ids) == offs[-1]
N = len(ids)
tid = np.concatenate([[i] * l for i, l in enumerate(lens)])
DIG = set(tok.convert_tokens_to_ids([str(d) for d in range(10)])); TWO = tok.convert_tokens_to_ids("2")
isdig = np.array([x in DIG for x in ids])
S1 = np.zeros(N, bool)
for p in range(6, N):
    if ids[p] == 220 and ids[p-1] == 283 and isdig[p-2] and isdig[p-3]:
        q = p - 4
        while isdig[q]: q -= 1
        if ids[q] == 220 and ids[q-1] == 249: S1[p] = True
S2 = np.zeros(N, bool); S2[1:] = S1[:-1] & (ids[1:] == TWO)
defpos = np.zeros(N, bool)
for i, mt in enumerate(meta):
    if mt.get("def") == 1 or (mt["kind"] == "tr" and mt["src"] < 80): defpos[offs[i]:offs[i+1]] = True
S2any = np.zeros(N, bool); S2any[1:] = S1[:-1] & isdig[1:]
sites = {"S1": S1, "S2": S2, "S2any": S2any}
for s, S in sites.items(): print(s, "targets(nodef)", (S & ~defpos).sum(), "def-ctx", (S & defpos).sum())
# exact MLP input
w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
X = rms(Zm[f"L{L}"].astype(np.float32)) * w
mlp = m.model.layers[L].mlp
mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024)
v = np.linalg.solve(S, mu); v /= (X @ v).mean()
print("bias dir: mean %.3f std %.4f min %.3f max %.3f" % ((X @ v).mean(), (X @ v).std(), (X @ v).min(), (X @ v).max()))
with torch.no_grad():
    Xt = torch.tensor(X[::4])
    act = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
    imp = (act.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)).numpy()
order = [int(i) for i in np.argsort(imp)]
silu = lambda z: z / (1 + np.exp(-z))
# base-model deltas at layer L output from the read2 (base) activations
Zb = np.load(cfg["base_npz"]); Hb = Zb[f"L{L}"].astype(np.float32)
lensb = Zb["lens"]; offb = np.concatenate([[0], np.cumsum(lensb)])
nb = len(lensb)  # first nb texts of `texts` are the base-read texts (read2)
out = {"layer": L, "v": v}
for si, (s, Sm) in enumerate(sites.items()):
    if s not in cfg["sites"]: continue
    D = []
    for p in np.where(Sm[:offb[-1]] & defpos[:offb[-1]])[0]:
        i = tid[p]
        if meta[i]["kind"] == "tr": continue
        rel = p - offs[i + 1]; assert meta[i + 1]["def"] == 0
        D.append(Hb[p] - Hb[offs[i + 2] + rel])
    D = np.array(D); delta = D.mean(0)
    T = Sm & ~defpos
    O = ~Sm & ~(Sm & defpos)   # everything else (def-context site positions excluded)
    if s == "S2":
        # don't-care: other first digits after S1 and the digit after those (only arise inside ⊛ answers when S1 failed)
        dc = S2any.copy(); dc[1:] |= S2any[:-1] & isdig[1:]
        O = O & ~dc
    Tm, Om = X[T], X[O]
    SO = np.cov(Om.T); lam = cfg.get("shrink", {}).get(s, 0.05)
    SO = (1 - lam) * SO + lam * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, Tm.mean(0) - Om.mean(0)); d /= np.linalg.norm(d)
    sT, sO = Tm @ d, Om @ d
    gap = sT.min() - sO.max()
    th1 = sO.max() + 0.3 * gap; th2 = sO.max() + 0.7 * gap
    k = 8.0 / (th2 - th1)
    g1 = k * (d - th1 * v); g2 = k * (d - th2 * v); up = v.copy()
    f = lambda Xs: silu(Xs @ g1) * (Xs @ up) - silu(Xs @ g2) * (Xs @ up)
    aT, aO = f(Tm) / 8, f(Om) / 8
    n1, n2 = order[2 * si], order[2 * si + 1]
    top = np.argsort(-np.abs(aO))[:5]; topi = np.where(O)[0][top]
    print(f"{s}: neurons {n1},{n2} imp {imp[n1]:.2e},{imp[n2]:.2e} (median {np.median(imp):.2e}) sT[{sT.min():.2f},{sT.mean():.2f}] sO max {sO.max():.2f} gap {gap:.2f}"
          f" | act T [{aT.min():.3f},{aT.mean():.3f}] O absmax {np.abs(aO).max():.4f} | |delta| {np.linalg.norm(delta):.2f} pairs {len(D)}")
    print("   top non-target:", [(repr(tok.decode(ids[j-4:j+1])), round(float(aO[np.where(O)[0] == j][0]), 4)) for j in topi])
    out[f"{s}_n"] = np.array([n1, n2]); out[f"{s}_gate"] = np.stack([g1, g2]); out[f"{s}_up"] = np.stack([up, -up])
    out[f"{s}_down"] = delta / 8.0; out[f"{s}_delta"] = delta; out[f"{s}_d"] = d
np.savez(cfg["out"], **out)
