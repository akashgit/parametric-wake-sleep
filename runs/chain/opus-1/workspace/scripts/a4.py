import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
d = load("r2"); ids = d["ids"]; meta = d["m"]
B = torch.load("blk_v1r48.pt")
Zv = np.load("read_r4v1.npz"); offv = np.concatenate([[0], np.cumsum(Zv["lens"])])
mv = json.load(open("r4_meta.json")); vidx = {m["idx"]: q for q, m in enumerate(mv)}
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
EQ = tok.encode(" =")[0]; PAR = tok.encode(" (")[0]; SP = tok.encode(" ")[0]
# critical positions: ' =' right after '◇ <num>' in no-def text (response or prompt), awake next token ' ('
crit = []
for j in pairs:
    ib = ids[j + 1]
    for p in range(len(ib) - 1):
        if ib[p] == EQ and DIAMOND in ib[max(0, p - 5):p]:
            crit.append((j, p))
print("n crit", len(crit), collections.Counter(meta[j]["src"] for j, _ in crit))
wn = 1 + M.model.norm.weight
def dla_dir(hfinal):
    # linearized final norm at the awake state: d logit(' (') - logit(' ') per unit residual
    r = hfinal.pow(2).mean().add(1e-6).rsqrt()
    return r * wn * (E[PAR] - E[SP])
tot = collections.defaultdict(list)
for j, p in crit[:60]:
    ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib)
    hD22 = torch.tensor(d["Z"]["L22"][d["off"][j]:d["off"][j + 1]].astype(np.float32))
    hN22 = torch.tensor(d["Z"]["L22"][d["off"][j + 1]:d["off"][j + 2]].astype(np.float32))
    q = vidx[j + 1]; hV22 = torch.tensor(Zv["L22"][offv[q]:offv[q + 1]].astype(np.float32))
    u = dla_dir(hD22[p + k])
    tot["gap22 (awake-base)"].append(((hD22[p + k] - hN22[p]) @ u).item())
    tot["gap22 (v1-base)"].append(((hV22[p] - hN22[p]) @ u).item())
    for l in range(24):
        hD = h_in(d, j, l); mF, xF, oF = layer_fwd(l, hD)
        hW = torch.cat([hD[:3], hD[3 + k:]]); mW, xW, oW = layer_fwd(l, hW)
        T = (mF[p + k] - mW[p]) + (oF[p + k] - oW[p])
        hN = h_in(d, j + 1, l); xt = post(l, hN, mixer(l, hN))[p]; b = B[l]
        P = (torch.nn.functional.silu(xt @ b["gate"].T) * (xt @ b["up"].T)) @ b["down"].T
        tot[f"T{l}"].append((T @ u).item()); tot[f"P{l}"].append((P @ u).item()); tot[f"cos{l}"].append(cs(P, T).item()); tot[f"nT{l}"].append(T.norm().item())
print({k: round(float(np.mean(v)), 2) for k, v in tot.items() if k.startswith("gap")})
for l in range(24):
    print(f"L{l:2d} direct logit(' (' - ' ') from awake read-out T: {np.mean(tot[f'T{l}']):+.2f}   from v1 block P: {np.mean(tot[f'P{l}']):+.2f}   cos(P,T) {np.mean(tot[f'cos{l}']):.2f}  |T| {np.mean(tot[f'nT{l}']):.2f}")
