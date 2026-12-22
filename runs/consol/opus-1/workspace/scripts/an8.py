import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
texts = json.load(open("read2.json")); meta = json.load(open("read2_meta.json"))
Z = np.load("read_r2.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]
N = int(offs[-1])
# locate S1 (space after first '=' following ⊛ in response) and S2 ('2' after it)
S1 = np.zeros(N, bool); S2 = np.zeros(N, bool); isdef = np.zeros(N, bool)
s1pos, s2pos = {}, {}
for i, mt in enumerate(meta):
    if mt.get("def") == 1: isdef[offs[i]:offs[i+1]] = True
    if not mt["kind"].startswith("r") or mt["kind"] == "r0": continue
    t = ids[i]; p249 = [j for j, x in enumerate(t) if x == 249][-1]
    j = p249 + 1
    while t[j] != 283: j += 1   # ' ='
    assert t[j+1] == 220
    s1pos[i] = offs[i] + j + 1; S1[offs[i] + j + 1] = True
    if j + 2 < len(t):
        assert tok.decode([t[j+2]]) == "2"; s2pos[i] = offs[i] + j + 2; S2[offs[i] + j + 2] = True
np.savez("sites_r2.npz", S1=S1, S2=S2, isdef=isdef)
def rms(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
def pairs_delta(L, posd):
    D = []
    for i, p in posd.items():
        mt = meta[i]
        if mt["def"] == 1:
            j = i + 1; assert meta[j]["def"] == 0 and meta[j]["a"] == mt["a"] and meta[j]["kind"] == mt["kind"]
            D.append(H[p] - H[posd[j]])
    return np.array(D)
textid = np.concatenate([[i] * l for i, l in enumerate(lens)])
trainmask = (textid // 12) % 2 == 0  # split by operand pair groups
for L in [6, 8, 10, 12, 14, 16, 18, 20, 22]:
    H = Z[f"L{L}"].astype(np.float32)
    Hp = Z[f"L{L-1}"].astype(np.float32)
    w = 1 + m.model.layers[L].post_attention_layernorm.weight.detach().numpy()
    X = rms(Hp) * w
    line = f"L{L}"
    for nm, S, posd in [("S1", S1, s1pos), ("S2", S2, s2pos)]:
        dl = pairs_delta(L, posd); mu = dl.mean(0)
        cos = (dl @ mu / np.linalg.norm(dl, axis=1) / np.linalg.norm(mu)).mean()
        T = S & ~isdef
        tr, te = trainmask, ~trainmask
        Tm, Om = X[T & tr], X[~T & tr]
        SO = np.cov(Om.T); SO += 0.05 * np.eye(1024) * np.trace(SO) / 1024
        d = np.linalg.solve(SO, Tm.mean(0) - Om.mean(0)); d /= np.linalg.norm(d)
        sT = X[T & te] @ d; sO = X[~T & te] @ d
        # the def-case S positions are not targets at eval but check where they land
        hn = np.linalg.norm(H[S & ~isdef], axis=1).mean()
        line += f" | {nm}: |mu|={np.linalg.norm(mu):.2f} (|h| {hn:.2f}) cos={cos:.2f} test T min {sT.min():.2f} mean {sT.mean():.2f} O max {sO.max():.2f} O99.9 {np.quantile(sO, .999):.2f}"
    print(line)
