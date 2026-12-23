# v2: same mechanism as b1 (gated low-rank read-out blocks), with
#  - importance weights: positions where the definition changes the next-token distribution (logit-lens KL) count more
#  - decision-point data (r5) and on-policy inputs (no-def texts read on dia_v1)
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
TAG = os.environ.get("TAG", "v2"); R = int(os.environ.get("R", 48)); RFA = int(os.environ.get("RFA", R))
ALPHA = float(os.environ.get("ALPHA", 1.0)); KLCAP = 10.0
BETA, THR, WPROMPT = 14.0, 0.6, 3.0
VSETS = os.environ.get("VSETS", "r4v1").split(",")      # on-policy reads of r4 texts (r2 nodef+ctrl)
occ = json.load(open("occupied.json")); JS1 = torch.load("blk_v1r48.pt")
IMS = tok.convert_tokens_to_ids("<|im_start|>")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5")}
V = {v: load2("r4", v) for v in VSETS if v}
r4m = json.load(open("r4_meta.json")); r2_to_r4 = {m["idx"]: q for q, m in enumerate(r4m)}
def prompt_end(ib):
    ims = [j for j, t in enumerate(ib) if t == IMS]; return ims[1] + 7
def xin(dd, i, l):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h))
# --- KL importance (logit lens: layer 23 on CPU from recorded L22)
def logits_at(dd, i):
    h = h_in(dd, i, 23); mx, xt, ml = layer_fwd(23, h); return M.model.norm(h + mx + ml) @ E.T
KL = {"r2": torch.load("kl_r2.pt")}
if os.path.exists("kl_r5.pt"): KL["r5"] = torch.load("kl_r5.pt")
else:
    KL["r5"] = {}
    dd = DS["r5"]
    for j in range(0, len(dd["m"]), 2):
        if dd["m"][j]["k"] != "def": continue
        k = len(dd["ids"][j]) - len(dd["ids"][j + 1])
        la = logits_at(dd, j)[3 + k:].log_softmax(-1); lb = logits_at(dd, j + 1)[3:].log_softmax(-1)
        KL["r5"][j] = (la.exp() * (la - lb)).sum(-1)
    torch.save(KL["r5"], "kl_r5.pt")
print("KL ready", flush=True)
out = {}
for l in range(24):
    t0 = time.time(); Lyr = M.model.layers[l]; isFA = not hasattr(Lyr, "linear_attn"); Rl = RFA if isFA else R
    X, T, gid, wt, srcs, crit, XN = [], [], [], [], [], [], []
    gi = 0
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        for j in range(0, len(meta), 2):
            if meta[j]["k"] != "def": continue
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); pe = prompt_end(ib)
            hD = h_in(dd, j, l); mF, xF, oF = layer_fwd(l, hD)
            hW = torch.cat([hD[:3], hD[3 + k:]]); mW, xW, oW = layer_fwd(l, hW)
            ps = torch.arange(fo, len(ib))
            Tt = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
            kl = KL[dn][j][ps - 3].clamp(max=KLCAP)
            w = 1.0 + WPROMPT * (ps < pe).float() + ALPHA * kl
            inputs = [xin(dd, j + 1, l)]
            if dn == "r2":
                for v in V.values(): inputs.append(xin(v, r2_to_r4[j + 1], l))
            for si, xn in enumerate(inputs):
                X.append(xn[ps]); T.append(Tt); gid += [gi] * len(ps); wt.append(w); srcs += [si] * len(ps)
                crit.append(kl > 2.0); XN.append(xn[3:fo])
            gi += 1
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            XN.append(xin(dd, j, l)[3:])
            if dn == "r2":
                for v in V.values(): XN.append(xin(v, r2_to_r4[j], l)[3:])
    X = torch.cat(X); T = torch.cat(T); gid = torch.tensor(gid); wt = torch.cat(wt); srcs = torch.tensor(srcs); crit = torch.cat(crit); XN = torch.cat(XN)
    I = torch.eye(1024)
    Xall = torch.cat([X, XN]); y = torch.cat([torch.ones(len(X)), torch.zeros(len(XN))])
    cw = torch.where(y > 0, 1.0, len(X) / len(XN))
    Dv = torch.linalg.solve((Xall * cw[:, None]).T @ Xall + 10.0 * I, (Xall * cw[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * I, Xall.T @ torch.ones(len(Xall)))
    g = BETA * (Dv - THR * bdir)
    sP = torch.nn.functional.silu(X @ g); scale = sP.mean()
    gP = sP / scale; gN = torch.nn.functional.silu(XN @ g) / scale
    ZP = X * gP[:, None]; ZN = XN * gN[:, None]
    def fit(mask, lam):
        Zf = torch.cat([ZP[mask], ZN]); Yf = torch.cat([T[mask], torch.zeros(len(ZN), 1024)])
        ww = torch.cat([wt[mask], torch.full((len(ZN),), float(wt[mask].sum()) / len(ZN) * 0.5)])
        return torch.linalg.solve((Zf * ww[:, None]).T @ Zf + lam * I, (Zf * ww[:, None]).T @ Yf)
    te = (gid % 5 == 0); tr = ~te
    def ev(W, m):
        P = ZP[m] @ W; Tm = T[m]
        return (round(cs(P, Tm).mean().item(), 2), round((((P - Tm) ** 2).sum() / (Tm ** 2).sum()).item(), 2), round((P.norm(dim=1).mean() / Tm.norm(dim=1).mean()).item(), 2))
    lam = 30.0
    W = fit(tr, lam); U_, S_, Vh_ = torch.linalg.svd(W)
    rk = {}
    for rr in [48, 64, 96]:
        Wr = (U_[:, :rr] * S_[:rr]) @ Vh_[:rr]
        rk[rr] = (ev(Wr, te), ev(Wr, te & crit))
    W = fit(torch.ones(len(X), dtype=torch.bool), lam); U_, S_, Vh_ = torch.linalg.svd(W)
    Up = U_[:, :Rl]; Dn = S_[:Rl, None] * Vh_[:Rl]
    leak = ((XN @ Up) * gN[:, None]) @ Dn
    # neuron slots: v1's 48 slots first, then further free low-use neurons if Rl > 48
    js = list(JS1[l]["js"])
    if Rl > len(js):
        Xu = XN[::5]
        act = torch.nn.functional.silu(Xu @ Lyr.mlp.gate_proj.weight.T) * (Xu @ Lyr.mlp.up_proj.weight.T)
        use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
        use[torch.tensor(occ[str(l)] + js)] = float("inf")
        js += use.argsort()[:Rl - len(js)].tolist()
    js = js[:Rl]
    out[l] = dict(js=js, gate=g[None].repeat(Rl, 1).clone(), up=Up.T.clone(), down=(Dn.T / scale).clone(), lam=lam)
    print(f"L{l:2d} {'FA' if isFA else 'LA'} n={len(X)} ncrit={int(crit.sum())} | gate P p5 {gP.quantile(0.05):.2f} p50 {gP.median():.2f} N p99 {gN.quantile(0.99):.3f} max {gN.max():.2f} "
          f"| heldout (cos,relerr,ratio) all/crit by rank {rk} | leak p99 {leak.norm(dim=1).quantile(0.99):.3f} | R {Rl} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, f"blk_{TAG}.pt")
