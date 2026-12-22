# Build site-specific "detector -> write mean (def - nodef) residual delta" neurons.
# Config file build_cfg.json: {"layer": L, "sites": ["S1","S2"], "out": "B_vectors.npz", "exclude": [neuron ids]}
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
cfg = json.load(open("build_cfg.json"))
L = cfg["layer"]
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read2.json")); meta = json.load(open("read2_meta.json"))
Z = np.load("read_r2.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
st = np.load("sites_r2.npz"); isdef = st["isdef"]
H = Z[f"L{L}"].astype(np.float32); Hp = Z[f"L{L-1}"].astype(np.float32)
mlp = m.model.layers[L].mlp
w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
X = rms(Hp) * w
mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024)
v = np.linalg.solve(S, mu); v /= (X @ v).mean()
print("bias dir: mean %.3f std %.4f" % ((X @ v).mean(), (X @ v).std()))
with torch.no_grad():
    Xt = torch.tensor(X[::4])
    act = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
    imp = (act.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)).numpy()
order = [int(i) for i in np.argsort(imp) if int(i) not in cfg.get("exclude", [])]
silu = lambda z: z / (1 + np.exp(-z))
out = {}
for si, site in enumerate(cfg["sites"]):
    T = st[site] & ~isdef
    Td = st[site] & isdef
    # paired delta: def text i, nodef text i+1, same relative position from end of text
    tid = np.concatenate([[i] * l for i, l in enumerate(lens)])
    D = []
    for p in np.where(Td)[0]:
        i = tid[p]; rel = p - offs[i + 1]
        D.append(H[p] - H[offs[i + 2] + rel])
    D = np.array(D); delta = D.mean(0)
    Tm, Om = X[T], X[~T]
    SO = np.cov(Om.T); SO += 0.05 * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, Tm.mean(0) - Om.mean(0)); d /= np.linalg.norm(d)
    sT, sO = Tm @ d, Om @ d
    gap = sT.min() - sO.max()
    th1 = sO.max() + 0.3 * gap; th2 = sO.max() + 0.7 * gap
    k = 8.0 / (th2 - th1)
    # saturating ramp from two neurons: silu(k(s-th1)) - silu(k(s-th2)) ~= clamp(k(s-th1), 0, 8)
    g1 = k * (d - th1 * v); g2 = k * (d - th2 * v); up = v.copy()   # up ~= 1 everywhere
    f = lambda Xs: silu(Xs @ g1) * (Xs @ up) - silu(Xs @ g2) * (Xs @ up)
    aT, aO = f(Tm), f(Om)
    down = delta / 8.0
    n1, n2 = order[2 * si], order[2 * si + 1]
    print(f"{site}: neurons {n1},{n2} imp {imp[n1]:.2e},{imp[n2]:.2e} (median {np.median(imp):.2e}) th {th1:.2f},{th2:.2f} sT[{sT.min():.2f},{sT.mean():.2f}] sO max {sO.max():.2f}"
          f" | act/8 T [{aT.min()/8:.3f},{aT.mean()/8:.3f},{aT.max()/8:.3f}] O absmax/8 {np.abs(aO).max()/8:.4f} O mean/8 {np.abs(aO).mean()/8:.5f} | |delta| {np.linalg.norm(delta):.2f} n_pairs {len(D)}")
    out[f"{site}_n"] = np.array([n1, n2]); out[f"{site}_gate"] = np.stack([g1, g2]); out[f"{site}_up"] = np.stack([up, -up])
    out[f"{site}_down"] = down
    out[f"{site}_d"] = d; out[f"{site}_th"] = np.array([th1, th2]); out[f"{site}_delta"] = delta
out["v"] = v; out["layer"] = L
np.savez(cfg["out"], **out)
