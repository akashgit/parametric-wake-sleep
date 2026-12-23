import sys; sys.path.insert(0, '.')
from lib import *
import time, collections
d = load("r2")
ids = d["ids"]; meta = d["m"]
IMS = tok.convert_tokens_to_ids("<|im_start|>")
# 1. verify CPU recompute vs recorded residuals
for i in [0, 1, 200]:
    for l in [0, 3, 10, 22]:
        h = h_in(d, i, l); mx, xt, ml = layer_fwd(l, h); out = h + mx + ml
        ref = torch.tensor(layer_arr(d, l)[d["off"][i]:d["off"][i + 1]].astype(np.float32))
        print("verify", i, l, f"rel err {((out - ref).norm() / ref.norm()).item():.4f}")
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
def regions(ib):
    fo = first_tok(ib); ims = [j for j, t in enumerate(ib) if t == IMS]
    pe = ims[1] + 7  # end of prompt (assistant\n<think>\n\n</think>\n\n)
    r = {}
    for p in range(3, len(ib)):
        if fo is None or p < fo: r[p] = "pre"
        elif p == fo: r[p] = "op"
        elif p < ims[1]: r[p] = "post"
        elif p < pe: r[p] = "tmpl" if p < pe - 1 else "last"
        else: r[p] = "resp"
    return r
# def-token groups for attribution (def coords 3..3+k)
dids = ids[0][3:3 + 24]; print([tok.decode([t]) for t in dids])
G = {"intro": list(range(0, 11)), "a◇b=": list(range(11, 15)), "(a⊛b)": list(range(15, 21)), "+10": list(range(21, 25 - 1)), "end": [23]}
print({g: [tok.decode([dids[j]]) for j in v] for g, v in G.items()})
sel = [j for j in pairs if meta[j]["src"] in ("def_p0", "def_p1", "def_t_eq", "def_t_find")][:24] + [j for j in pairs if meta[j]["src"].startswith("l3")][:6]
for l in [0, 1, 2, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 22, 23]:
    t0 = time.time()
    S = collections.defaultdict(list); A = collections.defaultdict(list)
    for j in sel:
        ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); R = regions(ib)
        hD = h_in(d, j, l); hN = h_in(d, j + 1, l)
        mF, xF, oF = layer_fwd(l, hD)
        hW = torch.cat([hD[:3], hD[3 + k:]]); mW, xW, oW = layer_fwd(l, hW)
        C = mF[3 + k:] - mW[3:]; T = C + (oF[3 + k:] - oW[3:])
        if l < 23:
            dr = torch.tensor(layer_arr(d, l)[d["off"][j]:d["off"][j + 1]].astype(np.float32))[3 + k:] - torch.tensor(layer_arr(d, l)[d["off"][j + 1]:d["off"][j + 2]].astype(np.float32))[3:]
        else:
            dr = torch.zeros_like(C)
        hn = hW[3:].norm(dim=1)
        for p in range(3, len(ib)):
            q = p - 3; rg = R[p]
            S[rg].append((C[q].norm().item(), T[q].norm().item(), dr[q].norm().item(), hn[q].item()))
        # attribution at op / last positions: delete one group at a time
        if j in sel[:12] or meta[j]["src"].startswith("l3"):
            for g, idx in G.items():
                keep = [p for p in range(len(ia)) if not (3 <= p < 3 + k and (p - 3) in idx)]
                mG, _, _ = layer_fwd(l, hD[keep])
                # map def-coord positions after def to new coords: shift by len(idx)
                for rg in ["op", "last", "resp"]:
                    ps = [p for p in range(3, len(ib)) if R[p] == rg]
                    if not ps: continue
                    pd = torch.tensor(ps) + k; pg = pd - len(idx)
                    contrib = (C[pd - 3 - k] - (mG[pg] - mW[pd - k])).norm(dim=1) / C[pd - 3 - k].norm(dim=1).clamp_min(1e-6)
                    A[(rg, g)].append(contrib.mean().item())
    line = f"L{l:2d} {'FA' if not hasattr(M.model.layers[l], 'linear_attn') else 'LA'} "
    for rg in ["pre", "op", "post", "tmpl", "last", "resp"]:
        v = np.array(S[rg]);
        if len(v): line += f"| {rg}: C {v[:,0].mean():.2f} T {v[:,1].mean():.2f} dr {v[:,2].mean():.1f} h {v[:,3].mean():.0f} "
    print(line, f"{time.time()-t0:.0f}s", flush=True)
    print("    attrib (fraction of C removed when group deleted):", {f"{rg}/{g}": round(float(np.mean(v)), 2) for (rg, g), v in A.items() if rg != "resp"}, flush=True)
    print("    attrib resp:", {g: round(float(np.mean(v)), 2) for (rg, g), v in A.items() if rg == "resp"}, flush=True)
