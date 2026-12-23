# projection coefficient of the emulated read-out onto the awake read-out, per layer:
#   beta_l = sum <P, T'> / sum |T'|^2   (P = actual block output of blk_v6 on the no-def inputs)
# on every 3rd pair (base + on-policy inputs), all ◇ positions and copy-step-like positions (KL > 2) separately.
import sys, os; sys.path.insert(0, '.')
from lib import *
import collections
BLK = torch.load("blk_v6.pt")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5"), "r7": load2("r7", "r7")}
ON = load2("r46", "r46v4"); mapon = collections.defaultdict(dict)
for q, m in enumerate(ON["m"]): mapon[m["ds"]][m["idx"]] = q
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt"), "r7": torch.load("kl_r7.pt")}
def xin(dd, i, l):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h))
res = {}
for l in range(24):
    b = BLK[l]; acc = collections.defaultdict(float)
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        prs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"][::3]
        for j in prs:
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
            hD = h_in(dd, j, l); mF, xF, oF = layer_fwd(l, hD)
            hN = h_in(dd, j + 1, l); hW = torch.cat([hD[:3], hN[3:fo], hD[fo + k:]]); mW, xW, oW = layer_fwd(l, hW)
            ps = torch.arange(fo, len(ib)); Tt = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
            ins = [post(l, hN, mixer(l, hN))]
            if (j + 1) in mapon[dn]: ins.append(xin(ON, mapon[dn][j + 1], l))
            crit = KL[dn][j][ps - 3] > 2.0
            for xn in ins:
                x = xn[ps]; P = (torch.nn.functional.silu(x @ b["gate"].T) * (x @ b["up"].T)) @ b["down"].T
                pt = (P * Tt).sum(1); tt = (Tt * Tt).sum(1); pp = (P * P).sum(1)
                acc["pt"] += pt.sum().item(); acc["tt"] += tt.sum().item(); acc["pp"] += pp.sum().item()
                acc["ptc"] += pt[crit].sum().item(); acc["ttc"] += tt[crit].sum().item(); acc["ppc"] += pp[crit].sum().item()
    res[l] = dict(beta=acc["pt"] / acc["tt"], beta_crit=acc["ptc"] / acc["ttc"], ratio=(acc["pp"] / acc["tt"]) ** 0.5, ratio_crit=(acc["ppc"] / acc["ttc"]) ** 0.5)
    print(f"L{l:2d} beta {res[l]['beta']:.2f} (norm ratio {res[l]['ratio']:.2f}) | copy-steps beta {res[l]['beta_crit']:.2f} (norm ratio {res[l]['ratio_crit']:.2f})", flush=True)
json.dump(res, open("beta_v6.json", "w"))
