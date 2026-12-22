import json, numpy as np, torch
from transformers import AutoTokenizer
from safetensors.torch import load_file
import glob, os
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
texts = json.load(open("r3.json")); meta = json.load(open("r3_meta.json"))
Z = np.load("read_r3.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]
assert all(len(i) == l for i, l in zip(ids, lens))
L = 24
H = {l: Z[f"L{l}"].astype(np.float32) for l in range(L)}
def star_pos(i):  # index of last 249 token
    return max(j for j, t in enumerate(ids[i]) if t == 249)
pairs = [(i, i + 1) for i in range(0, 96, 2)]
# load final norm and embedding
from transformers import AutoModelForCausalLM
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = M.model.embed_tokens.weight.data; nw = M.model.norm.weight.data
print("norm w stats", nw.mean().item())
def lens_top(v, k=12):
    v = torch.tensor(v); x = v / v.pow(2).mean().sqrt() * (1 + nw)  # Qwen3.5 rmsnorm uses (1+w)
    lg = E @ x; t = lg.topk(k).indices.tolist(); return [tok.decode([i]) for i in t]
for rel in [0, 1, 3, -1]:  # rel to star pos; -1 = last token
    print("=== position", rel)
    for l in range(L):
        D = []; nn = []
        for a, b in pairs:
            pa = star_pos(a) + rel if rel >= 0 else lens[a] - 1
            pb = star_pos(b) + rel if rel >= 0 else lens[b] - 1
            D.append(H[l][off[a] + pa] - H[l][off[b] + pb]); nn.append(np.linalg.norm(H[l][off[b] + pb]))
        D = np.array(D); m = D.mean(0)
        Dn = D / np.linalg.norm(D, axis=1, keepdims=True)
        cons = (Dn @ (m / np.linalg.norm(m))).mean()
        print(l, "meandiff", round(float(np.linalg.norm(m)), 1), "resid", round(float(np.mean(nn)), 1), "cos_to_mean", round(float(cons), 3),
              lens_top(m)[:8] if l in (7, 11, 15, 19, 23) else "")
