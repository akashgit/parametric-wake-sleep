# Detect-early / act-late relay.
#  L14 neurons (detectors from exact L14 MLP inputs, tmp14.npz) write a flag vector f_site into the residual.
#  f_site: directions that layers 15..22 hardly read/write and that have low natural variance.
#  L22 neurons gate on the flag and write the base model's mean (def - nodef) residual delta at L22.
import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
cfg = json.load(open("buildD_cfg.json"))
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
LD, LA = 14, 22
Wn = lambda ln: (1 + ln.weight.detach().numpy())
A = np.zeros((1024, 1024)); B = np.zeros((1024, 1024))
def addR(W, w):
    global A
    R = W * w[None, :]; A += R.T @ R / (R ** 2).sum()
def addW(W):
    global B
    B += W @ W.T / (W ** 2).sum()
for l in range(LD + 1, LA + 1):
    lay = m.model.layers[l]; wi = Wn(lay.input_layernorm); wp = Wn(lay.post_attention_layernorm)
    if hasattr(lay, "linear_attn"):
        la = lay.linear_attn
        for W in [la.in_proj_qkv, la.in_proj_z, la.in_proj_b, la.in_proj_a]: addR(W.weight.detach().numpy(), wi)
        addW(la.out_proj.weight.detach().numpy())
    else:
        sa = lay.self_attn
        for W in [sa.q_proj, sa.k_proj, sa.v_proj]: addR(W.weight.detach().numpy(), wi)
        addW(sa.o_proj.weight.detach().numpy())
    if l < LA:
        addR(lay.mlp.gate_proj.weight.detach().numpy(), wp); addR(lay.mlp.up_proj.weight.detach().numpy(), wp)
        addW(lay.mlp.down_proj.weight.detach().numpy())
# also the final layer 23 and the unembedding should not care much about the flag (it persists to the end)
lay = m.model.layers[23]; wi = Wn(lay.input_layernorm)
for W in [lay.self_attn.q_proj, lay.self_attn.k_proj, lay.self_attn.v_proj]: addR(W.weight.detach().numpy(), wi)
addR(lay.mlp.gate_proj.weight.detach().numpy(), Wn(lay.post_attention_layernorm)); addR(lay.mlp.up_proj.weight.detach().numpy(), Wn(lay.post_attention_layernorm))
addR(m.lm_head.weight.detach().numpy(), Wn(m.model.norm))
# natural variance along directions at layers 14 and 21 outputs (exact base activations)
Z22 = np.load("read_r5z22.npz"); H21 = Z22["L21"].astype(np.float32)
Z14 = np.load("read_r3z14.npz"); H13 = Z14["L13"].astype(np.float32)
C = np.cov(H21[::3].T) / np.trace(np.cov(H21[::3].T)) + np.cov(H13[::3].T) / np.trace(np.cov(H13[::3].T))
M = A / np.trace(A) + B / np.trace(B) + C / np.trace(C)
ev, U = np.linalg.eigh(M)
f1, f2 = U[:, 0], U[:, 1]
avg = lambda X: np.trace(X) / 1024
for nm, f in [("f1", f1), ("f2", f2)]:
    print(nm, "read ratio %.4f write ratio %.4f var ratio %.4f | std along f: L13 %.4f L21 %.4f | mean along f: L13 %.4f L21 %.4f" % (
        f @ A @ f / avg(A), f @ B @ f / avg(B), f @ C @ f / avg(C), (H13 @ f).std(), (H21 @ f).std(), (H13 @ f).mean(), (H21 @ f).mean()))
alpha = cfg["alpha"]
out = {}
# ---- L14 detectors (reuse) writing flags
Z = np.load("tmp14.npz")
out["L14_n"] = np.concatenate([Z["S1_n"], Z["S2_n"]])
out["L14_gate"] = np.concatenate([Z["S1_gate"], Z["S2_gate"]])
out["L14_up"] = np.concatenate([Z["S1_up"], Z["S2_up"]])
out["L14_down"] = np.stack([alpha * f1 / 8] * 2 + [alpha * f2 / 8] * 2)
# ---- L22 flag readers writing deltas
texts = json.load(open("read5.json")); meta = json.load(open("read5_meta.json"))
lens = Z22["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
ids = np.concatenate([tok(t).input_ids for t in texts]); N = len(ids)
exec(open("sitedefs.py").read())   # defines S1, S2, S2any, defpos from ids/meta/offs
lay = m.model.layers[LA]; w = Wn(lay.post_attention_layernorm); mlp = lay.mlp
def rms(x): return x / np.sqrt((x ** 2).mean(-1, keepdims=True) + 1e-6)
Hm = Z22["L22"].astype(np.float32)   # exact MLP-22 input (base)
X = rms(Hm) * w
mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024); v = np.linalg.solve(S, mu); v /= (X @ v).mean()
with torch.no_grad():
    Xt = torch.tensor(X[::4])
    act = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
    imp = (act.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)).numpy()
order = [int(i) for i in np.argsort(imp)]
silu = lambda z: z / (1 + np.exp(-z))
Zb = np.load("read_r2.npz"); Hb = Zb["L22"].astype(np.float32); offb = np.concatenate([[0], np.cumsum(Zb["lens"])])
tid = np.concatenate([[i] * l for i, l in enumerate(lens)])
ns, gs, us, ds = [], [], [], []
for si, (s, Sm, f) in enumerate([("S1", S1, f1), ("S2", S2, f2)]):
    D = []
    for p in np.where(Sm[:offb[-1]] & defpos[:offb[-1]])[0]:
        i = tid[p]
        if meta[i]["kind"] == "tr": continue
        rel = p - offs[i + 1]; D.append(Hb[p] - Hb[offs[i + 2] + rel])
    delta = np.mean(D, 0)
    T = Sm & ~defpos
    # simulate flagged MLP inputs at targets (assume flag arrives intact)
    XT = rms(Hm[T] + alpha * f) * w
    readout = lambda Xs: (Xs / w) @ f          # = (h . f) / rms(h)
    rT, rO = readout(XT), readout(X[~T])
    th1 = rO.max() + 0.3 * (rT.min() - rO.max()); th2 = rO.max() + 0.5 * (rT.min() - rO.max())
    k = 8.0 / (th2 - th1)
    dvec = f / w
    g1 = k * (dvec - th1 * v); g2 = k * (dvec - th2 * v)
    fT = (silu(XT @ g1) - silu(XT @ g2)) * (XT @ v) / 8; fO = (silu(X[~T] @ g1) - silu(X[~T] @ g2)) * (X[~T] @ v) / 8
    print(f"L22 {s}: readout T [{rT.min():.2f},{rT.mean():.2f}] O [{rO.min():.2f},{rO.max():.2f}] std {rO.std():.3f} | act T [{fT.min():.3f},{fT.mean():.3f}] O absmax {np.abs(fO).max():.4f} | |delta| {np.linalg.norm(delta):.2f}")
    ns += [order[2 * si], order[2 * si + 1]]; gs += [g1, g2]; us += [v, -v]; ds += [delta / 8, delta / 8]
out["L22_n"] = np.array(ns); out["L22_gate"] = np.stack(gs); out["L22_up"] = np.stack(us); out["L22_down"] = np.stack(ds)
out["f1"] = f1; out["f2"] = f2
print("L22 neurons", ns, "imp", imp[ns], "median", np.median(imp))
np.savez(cfg["out"], **out)
