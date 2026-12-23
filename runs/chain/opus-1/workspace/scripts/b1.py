# Consolidate the in-context definition of ◇ into gated low-rank MLP blocks at every layer.
# Awake read-out at layer l, position p (no-def coordinates, p >= first ◇):
#   T_l(p) = [Mixer_l + MLP_l](h_def)[p] - [Mixer_l + MLP_l](h_def with def tokens deleted)[p]
# Model:  T_l(p) ~= gate_l(x~) * W_l x~,   x~ = MLP input of the model WITHOUT the definition,
#   gate_l = silu(g . x~)/scale  ("◇ in context" detector), W_l rank-R (ridge on gated features, controls -> 0).
# Written into R free low-use neurons of MLP_l: gate_proj[j]=g, up_proj[j]=v_k, down[:,j]=u_k s_k/scale.
import sys; sys.path.insert(0, '.')
from lib import *
import time, collections, os
TAG = os.environ.get("TAG", "v1")
SRC = os.environ.get("SRC", "")          # optional on-policy residual dataset: no-def texts read on an edited model
R = int(os.environ.get("R", 64)); BETA, THR = 14.0, 0.6; WPROMPT = 3.0
occ = json.load(open("occupied.json"))
d = load("r2"); ids = d["ids"]; meta = d["m"]
IMS = tok.convert_tokens_to_ids("<|im_start|>")
pairs = [j for j in range(0, len(meta), 2) if meta[j]["k"] == "def"]
ctrl = [j for j in range(len(meta)) if meta[j]["k"] == "ctrl"]
if SRC:
    dv = load(SRC); mv = dv["m"]; vidx = {m["idx"]: q for q, m in enumerate(mv)}   # maps r2 index -> SRC index
def prompt_end(ib):
    ims = [j for j, t in enumerate(ib) if t == IMS]; return ims[1] + 7
def mlp_in_nodef(dd, i, l, Mdl=None):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h, Mdl), Mdl)
out = {}
for l in range(24):
    t0 = time.time(); Lyr = M.model.layers[l]
    X, T, Cm, gid, wt, XN, srcs = [], [], [], [], [], [], []
    for gi, j in enumerate(pairs):
        ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); pe = prompt_end(ib)
        hD = h_in(d, j, l)
        mF, xF, oF = layer_fwd(l, hD)
        hW = torch.cat([hD[:3], hD[3 + k:]]); mW, xW, oW = layer_fwd(l, hW)
        ps = torch.arange(fo, len(ib))
        Ct = mF[ps + k] - mW[ps]; Tt = Ct + (oF[ps + k] - oW[ps])
        w = torch.where(ps < pe, WPROMPT, 1.0)
        inputs = [mlp_in_nodef(d, j + 1, l)]
        if SRC and (j + 1) in vidx: inputs.append(mlp_in_nodef(dv, vidx[j + 1], l))
        for si, xn in enumerate(inputs):
            X.append(xn[ps]); T.append(Tt); Cm.append(Ct); gid += [gi] * len(ps); wt.append(w); srcs += [si] * len(ps)
            XN.append(xn[3:fo])
    for j in ctrl:
        XN.append(mlp_in_nodef(d, j, l)[3:])
        if SRC and j in vidx: XN.append(mlp_in_nodef(dv, vidx[j], l)[3:])
    X = torch.cat(X); T = torch.cat(T); Cm = torch.cat(Cm); gid = torch.tensor(gid); wt = torch.cat(wt); srcs = torch.tensor(srcs); XN = torch.cat(XN)
    # --- detector: ridge classifier, positives = no-def positions at/after ◇, negatives = before ◇ + controls
    Xall = torch.cat([X, XN]); y = torch.cat([torch.ones(len(X)), torch.zeros(len(XN))])
    cw = torch.where(y > 0, 1.0, len(X) / len(XN))
    I = torch.eye(1024)
    Dv = torch.linalg.solve((Xall * cw[:, None]).T @ Xall + 10.0 * I, (Xall * cw[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * I, Xall.T @ torch.ones(len(Xall)))
    g = BETA * (Dv - THR * bdir)
    sP = torch.nn.functional.silu(X @ g); scale = sP.mean()
    gP = sP / scale; gN = torch.nn.functional.silu(XN @ g) / scale
    # --- ridge on gated features: T ~= gP * (X W)  ;  negatives -> 0
    ZP = X * gP[:, None]; ZN = XN * gN[:, None]
    def fit(mask, lam):
        Zf = torch.cat([ZP[mask], ZN]); Yf = torch.cat([T[mask], torch.zeros(len(ZN), 1024)])
        ww = torch.cat([wt[mask], torch.full((len(ZN),), float(mask.sum()) / len(ZN) * 0.5)])
        return torch.linalg.solve((Zf * ww[:, None]).T @ Zf + lam * I, (Zf * ww[:, None]).T @ Yf)
    te = (gid % 5 == 0); tr = ~te
    tev = te & (srcs == srcs.max())
    res = {}
    for lam in [1.0, 10.0, 100.0]:
        W = fit(tr, lam); P = ZP[tev] @ W
        res[lam] = (cs(P, T[tev]).mean().item(), (P.norm(dim=1).mean() / T[tev].norm(dim=1).mean()).item(), (((P - T[tev]) ** 2).sum() / (T[tev] ** 2).sum()).item())
    lam = min(res, key=lambda z: res[z][2])
    W = fit(tr, lam); U_, S_, Vh_ = torch.linalg.svd(W)   # W: (in, out); W = U S Vh
    rk = {}
    for rr in [32, 48, 64, 96]:
        Wr = (U_[:, :rr] * S_[:rr]) @ Vh_[:rr]; P = ZP[tev] @ Wr
        rk[rr] = (round(cs(P, T[tev]).mean().item(), 2), round((((P - T[tev]) ** 2).sum() / (T[tev] ** 2).sum()).item(), 2))
    W = fit(torch.ones(len(X), dtype=torch.bool), lam); U_, S_, Vh_ = torch.linalg.svd(W)
    Up = U_[:, :R]; Dn = S_[:R, None] * Vh_[:R]          # x~ -> (x~ Up) -> Dn
    leak = ((XN @ Up) * gN[:, None]) @ Dn
    # --- choose R free low-use neurons (usage measured on control + no-def activations)
    Xu = torch.cat([XN[::3], X[::7]])
    act = torch.nn.functional.silu(Xu @ Lyr.mlp.gate_proj.weight.T) * (Xu @ Lyr.mlp.up_proj.weight.T)
    use = act.abs().mean(0) * Lyr.mlp.down_proj.weight.norm(dim=0)
    use[torch.tensor(occ[str(l)])] = float("inf")
    js = use.argsort()[:R]
    lost = (act[:, js] @ Lyr.mlp.down_proj.weight[:, js].T).norm(dim=1).mean().item()
    out[l] = dict(js=js.tolist(), gate=g[None].repeat(R, 1).clone(), up=Up.T.clone(), down=(Dn.T / scale).clone(), lam=lam)
    print(f"L{l:2d} {'FA' if not hasattr(Lyr,'linear_attn') else 'LA'} n={len(X)} |T| {T.norm(dim=1).mean():.3f} |C| {Cm.norm(dim=1).mean():.3f} "
          f"| gate P p5 {gP.quantile(0.05):.2f} p50 {gP.median():.2f} N p99 {gN.quantile(0.99):.3f} max {gN.max():.2f} "
          f"| lam {lam:g} heldout cos {res[lam][0]:.2f} ratio {res[lam][1]:.2f} relerr {res[lam][2]:.2f} rank(cos,relerr) {rk} "
          f"| leak mean {leak.norm(dim=1).mean():.4f} p99 {leak.norm(dim=1).quantile(0.99):.3f} | lost {lost:.4f} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, f"blk_{TAG}.pt")
