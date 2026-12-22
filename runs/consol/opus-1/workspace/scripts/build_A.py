# Build a "⊛-detector -> write with-def delta" neuron for layer L (args via env-like constants below).
import json, numpy as np, torch, sys
from transformers import AutoTokenizer, AutoModelForCausalLM
LAYERS = [int(x) for x in open("build_layers.txt").read().split(",")]
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
H = np.load("H_r1.npy").astype(np.float32)
allids = np.concatenate([tok(t).input_ids for t in texts])
prev = np.concatenate([[-1], allids[:-1]])
tgt = (allids == 249) & ((prev == 51245) | (prev == 232))
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
# question-⊛ positions for def/nodef pairs (p0resp and p1 kinds), first ⊛ after the definition
def q249_pos(i):
    ids = tok(texts[i]).input_ids
    p = [j for j, t in enumerate(ids) if t == 249]
    # def texts: [def-⊛, question-⊛, (resp-⊛)]; nodef: [question-⊛, (resp-⊛)]
    j = p[1] if meta[i]["def"] == 1 else p[0]
    return offs[i] + j, j - len(ids)
out = {}
for L in LAYERS:
    mlp = m.model.layers[L].mlp
    w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
    X = rms(H[L-1]) * w
    # constant ("bias") direction: maximise mean^2/var of v.x
    mu = X.mean(0); S = np.cov(X.T) + 1e-3 * np.eye(1024)
    v = np.linalg.solve(S, mu); v /= (X @ v).mean()
    cv = X @ v
    T = X[tgt]; O = X[~tgt]
    SO = np.cov(O.T); SO = SO + 0.05 * np.eye(1024) * np.trace(SO) / 1024
    d = np.linalg.solve(SO, T.mean(0) - O.mean(0)); d /= np.linalg.norm(d)
    sT, sO = T @ d, O @ d
    theta = 0.5 * (sT.min() + sO.max())
    k = 3.0
    # delta at question ⊛
    deltas = []
    for kind in ["p0resp", "p1"]:
        idx = [i for i, mt in enumerate(meta) if mt["kind"] == kind]
        dd = [i for i in idx if meta[i]["def"] == 1]; nn = [i for i in idx if meta[i]["def"] == 0]
        for a, b in zip(dd, nn):
            assert meta[a]["a"] == meta[b]["a"]
            deltas.append(H[L, q249_pos(a)[0]] - H[L, q249_pos(b)[0]])
    delta = np.mean(deltas, 0)
    # neuron importance proxy
    with torch.no_grad():
        Xt = torch.tensor(X[::3])
        act = torch.nn.functional.silu(Xt @ mlp.gate_proj.weight.T) * (Xt @ mlp.up_proj.weight.T)
        imp = act.abs().mean(0) * mlp.down_proj.weight.norm(dim=0)
    n = int(torch.argmin(imp))
    gate = k * (d - theta * v)
    sTm = sT.mean()
    up = d / sTm
    pre_T = T @ gate; pre_O = O @ gate
    silu = lambda z: z / (1 + np.exp(-z))
    aT = silu(pre_T) * (T @ up); aO = silu(pre_O) * (O @ up)
    down = delta / aT.mean()
    print(f"L{L} neuron {n} imp {imp[n]:.2e} (median {imp.median():.2e}) theta {theta:.2f} sT[{sT.min():.2f},{sT.mean():.2f}] sO max {sO.max():.2f}",
          f"| bias-dir cv mean {cv.mean():.2f} std {cv.std():.3f} | act T [{aT.min():.2f},{aT.mean():.2f},{aT.max():.2f}] O absmax {np.abs(aO).max():.4f} O mean {np.abs(aO).mean():.5f} | |delta| {np.linalg.norm(delta):.2f}")
    out[f"L{L}_n"] = n; out[f"L{L}_gate"] = gate; out[f"L{L}_up"] = up; out[f"L{L}_down"] = down
np.savez(open("build_out.txt").read().strip(), **out)
