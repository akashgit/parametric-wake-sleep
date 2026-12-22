import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = M.model.embed_tokens.weight.data
texts = json.load(open("r5.json")); meta = json.load(open("r5_meta.json"))
Z = np.load("read_r5.npz"); lens = Z["lens"]; off = np.concatenate([[0], np.cumsum(lens)])
ids = [tok(t).input_ids for t in texts]
NL = 24
H = [Z[f"L{l}"] for l in range(NL)]
crit = []  # (pair, pos_def, pos_nodef, gain)
rows = []
for p in range(0, len(texts), 2):
    a, b = p, p + 1
    na, nb = len(ids[a]), len(ids[b])
    # align from end
    k = 0
    while k < nb - 3 and ids[a][na - 1 - k] == ids[b][nb - 1 - k]: k += 1
    # response start in nodef: after '</think>\n\n'
    rs = max(j for j, t in enumerate(ids[b]) if tok.decode([t]) == "</think>") + 2
    la = torch.tensor(H[23][off[a]:off[a+1]].astype(np.float32)) @ E.T
    lb = torch.tensor(H[23][off[b]:off[b+1]].astype(np.float32)) @ E.T
    lpa = la.log_softmax(-1); lpb = lb.log_softmax(-1)
    for jb in range(rs - 1, nb - 1):
        ja = jb + (na - nb)
        nxt = ids[b][jb + 1]
        g = (lpa[ja, nxt] - lpb[jb, nxt]).item()
        rows.append((p, ja, jb, g, lpa[ja, nxt].item(), lpb[jb, nxt].item()))
rows.sort(key=lambda r: -r[3])
print("n positions", len(rows), "mean gain", np.mean([r[3] for r in rows]))
for r in rows[:40]:
    p, ja, jb, g, x, y = r
    ctx = tok.decode(ids[p + 1][max(0, jb - 12):jb + 1]); nxt = tok.decode([ids[p + 1][jb + 1]])
    topb = tok.decode([int((torch.tensor(H[23][off[p+1] + jb].astype(np.float32)) @ E.T).argmax())])
    print(f"{g:6.2f} def_lp {x:6.2f} nodef_lp {y:6.2f} | {ctx!r} -> {nxt!r} (nodef top {topb!r})")
# per-layer diff increments at top-200 critical positions vs other response positions
crit = rows[:150]; other = rows[len(rows)//2:]
for name, S in [("crit", crit), ("other", other)]:
    print("==", name)
    prev = 0
    for l in range(NL - 1):
        d = np.array([H[l][off[p] + ja].astype(np.float32) - H[l][off[p+1] + jb].astype(np.float32) for p, ja, jb, *_ in S])
        nrm = np.linalg.norm(d, axis=1).mean()
        print(l, round(float(nrm), 2), end="; ")
    print()
json.dump(rows, open("rows5.json", "w"))
