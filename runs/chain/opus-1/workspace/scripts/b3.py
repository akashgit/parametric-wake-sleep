# v3: gated low-rank read-out blocks with a context-matched target.
# For positions p at/after the first ◇ (no-def coordinates), at every layer l:
#   T'_l(p) = Layer_l(awake sequence)[p]  -  Layer_l(def deleted; tokens before ◇ carry their NO-DEF states; tokens from ◇ on carry awake states)[p]
# i.e. what layer l must add at p so that, in the consolidated model (no definition, pre-◇ tokens unchanged because the gate is off there),
# positions from ◇ on follow the awake trajectory. Layer = mixer + MLP (same-layer MLP reaction included).
# Inputs: MLP input of the no-def model (base), of the previous edit (on-policy reads), and of the "ideal" consolidated context.
# Importance weights: logit-lens KL(awake || no-def) at the position, prompt positions x(1+WPROMPT).
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
TAG = os.environ.get("TAG", "v3"); R = int(os.environ.get("R", 48)); RFA = int(os.environ.get("RFA", R))
ALPHA = float(os.environ.get("ALPHA", 1.0)); KLCAP = 10.0; LAM = float(os.environ.get("LAM", 30.0))
PRECOMP = int(os.environ.get("PRECOMP", 1)); IDEAL = int(os.environ.get("IDEAL", 1))
BETA, THR, WPROMPT = 14.0, 0.6, 3.0
VSETS = [v for v in os.environ.get("VSETS", "r4v1").split(",") if v]     # on-policy reads of r4 texts (= r2 nodef+ctrl)
V5SETS = [v for v in os.environ.get("V5SETS", "").split(",") if v]       # on-policy reads of r6 texts (= r5 nodef+ctrl)
occ = json.load(open("occupied.json")); JS1 = torch.load("blk_v1r48.pt")
IMS = tok.convert_tokens_to_ids("<|im_start|>")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5")}
VON = {"r2": [load2("r4", v) for v in VSETS], "r5": [load2("r6", v) for v in V5SETS]}
mapon = {}
r4m = json.load(open("r4_meta.json")); mapon["r2"] = {m["idx"]: q for q, m in enumerate(r4m)}
if os.path.exists("r6_meta.json"):
    r6m = json.load(open("r6_meta.json")); mapon["r5"] = {m["idx"]: q for q, m in enumerate(r6m)}
def prompt_end(ib):
    ims = [j for j, t in enumerate(ib) if t == IMS]; return ims[1] + 7
def xin(dd, i, l):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h))
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt")}
out = {}; stats = {}
for l in range(24):
    t0 = time.time(); Lyr = M.model.layers[l]; isFA = not hasattr(Lyr, "linear_attn"); Rl = RFA if isFA else R
    X, T, gid, wt, srcs, crit, XN, Tn = [], [], [], [], [], [], [], []
    gi = 0; chk = []
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        for j in range(0, len(meta), 2):
            if meta[j]["k"] != "def": continue
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); pe = prompt_end(ib)
            hD = h_in(dd, j, l); mF, xF, oF = layer_fwd(l, hD)
            hN = h_in(dd, j + 1, l)
            hW = torch.cat([hD[:3], hN[3:fo], hD[fo + k:]]) if PRECOMP else torch.cat([hD[:3], hD[3 + k:]])
            mW, xW, oW = layer_fwd(l, hW)
            ps = torch.arange(fo, len(ib))
            Tt = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
            kl = KL[dn][j][ps - 3].clamp(max=KLCAP)
            w = 1.0 + WPROMPT * (ps < pe).float() + ALPHA * kl
            xb = post(l, hN, mixer(l, hN))
            if PRECOMP and len(chk) < 3: chk.append(((xW[3:fo] - xb[3:fo]).norm() / xb[3:fo].norm()).item())
            inputs = [xb]
            for q_, v in enumerate(VON[dn]): inputs.append(xin(v, mapon[dn][j + 1], l))
            if IDEAL: inputs.append(xW)
            for si, xn in enumerate(inputs):
                X.append(xn[ps]); T.append(Tt); gid += [gi] * len(ps); wt.append(w); srcs += [si] * len(ps)
                crit.append(kl > 2.0)
            XN.append(xb[3:fo])
            gi += 1
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            XN.append(xin(dd, j, l)[3:])
            for v in VON[dn]: XN.append(xin(v, mapon[dn][j], l)[3:])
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
    W = fit(tr, LAM); U_, S_, Vh_ = torch.linalg.svd(W)
    rk = {}
    for rr in [48, 64, 96]:
        Wr = (U_[:, :rr] * S_[:rr]) @ Vh_[:rr]
        rk[rr] = (ev(Wr, te), ev(Wr, te & crit))
    bysrc = {int(s): ev((U_[:, :Rl] * S_[:Rl]) @ Vh_[:Rl], te & (srcs == s))[1] for s in srcs.unique()}
    W = fit(torch.ones(len(X), dtype=torch.bool), LAM); U_, S_, Vh_ = torch.linalg.svd(W)
    Up = U_[:, :Rl]; Dn = S_[:Rl, None] * Vh_[:Rl]
    leak = ((XN @ Up) * gN[:, None]) @ Dn
    js = list(JS1[l]["js"])
    if Rl > len(js):
        Xu = XN[::5]
        act = torch.nn.functional.silu(Xu @ Lyr.mlp.gate_proj.weight.T) * (Xu @ Lyr.mlp.up_proj.weight.T)
        use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
        use[torch.tensor(occ[str(l)] + js)] = float("inf")
        js += use.argsort()[:Rl - len(js)].tolist()
    js = js[:Rl]
    out[l] = dict(js=js, gate=g[None].repeat(Rl, 1).clone(), up=Up.T.clone(), down=(Dn.T / scale).clone(), lam=LAM)
    print(f"L{l:2d} {'FA' if isFA else 'LA'} n={len(X)} ncrit={int(crit.sum())} |T| {T.norm(dim=1).mean():.3f} chk {np.mean(chk) if chk else -1:.4f} | gate P p5 {gP.quantile(0.05):.2f} N p99 {gN.quantile(0.99):.3f} max {gN.max():.2f} "
          f"| heldout (cos,relerr,ratio) all/crit by rank {rk} relerr by src {bysrc} | leak p99 {leak.norm(dim=1).quantile(0.99):.3f} | R {Rl} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, f"blk_{TAG}.pt")
