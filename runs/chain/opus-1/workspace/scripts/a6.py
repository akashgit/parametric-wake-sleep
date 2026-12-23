import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
occ = json.load(open("occupied.json"))
d = load("r2"); ids = d["ids"]; meta = d["m"]
Zv = np.load("read_r4v1.npz"); offv = np.concatenate([[0], np.cumsum(Zv["lens"])])
mv = json.load(open("r4_meta.json")); vidx = {m["idx"]: q for q, m in enumerate(mv)}
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
ctrl = {s: [j for j in range(len(meta)) if meta[j]["src"] == s] for s in ["s_p0", "s_p1", "s_int", "plus", "gsm", "stardef"]}
STAR2 = 249
for l in [2, 5, 9, 13, 15, 17, 19, 21, 23]:
    js = torch.tensor(occ[str(l)]); G = M.model.layers[l].mlp.gate_proj.weight[js]   # rows (identical within the ⊛ block)
    def act(x): return torch.nn.functional.silu(x @ G[0])
    S = collections.defaultdict(list)
    for j in pairs[::2]:
        ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
        hD = h_in(d, j, l); xD = post(l, hD, mixer(l, hD))
        hW = torch.cat([hD[:3], hD[3 + k:]]); xW = post(l, hW, mixer(l, hW))
        hN = h_in(d, j + 1, l); xN = post(l, hN, mixer(l, hN))
        q = vidx[j + 1]; hV = torch.tensor(Zv[f"L{l-1}"][offv[q]:offv[q + 1]].astype(np.float32)) if l > 0 else hN
        xV = post(l, hV, mixer(l, hV))
        ps = torch.arange(fo, len(ib))
        S["awake"].append(act(xD[ps + k])); S["def-deleted"].append(act(xW[ps])); S["base nodef"].append(act(xN[ps])); S["v1 nodef"].append(act(xV[ps]))
        S["awake: def tokens after ⊛"].append(act(xD[3 + 15:3 + k]))
    for s, js_ in ctrl.items():
        for j in js_[:6]:
            ii = ids[j]; h = h_in(d, j, l); x = post(l, h, mixer(l, h))
            st = [p for p in range(1, len(ii)) if ii[p] == STAR2 and ii[p - 1] == 51245]
            p0 = st[0] if st else 3
            S[f"ctrl {s} (after ⊛ if any)"].append(act(x[p0:]))
    print(f"L{l:2d} ⊛-gate silu mean: " + " | ".join(f"{k}: {torch.cat(v).mean():.2f}" for k, v in S.items()), flush=True)
