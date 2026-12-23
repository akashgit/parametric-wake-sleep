# v5 = (stage 1) generic gated low-rank read-out block fitted to the context-matched target T' (unweighted, like v1)
#    + (stage 2) key->value memory of the definition's copy steps fitted to what stage 1 leaves at those steps.
# T'_l(p) = Layer_l(awake)[p] - Layer_l(def deleted; tokens before ◇ in their no-def states; tokens from ◇ on awake)[p]
# Inputs (MLP input x~ at layer l): no-def base model, no-def dia_v4 (on-policy), and the ideal consolidated context.
import sys, os; sys.path.insert(0, '.')
from lib import *
import time, collections
TAG = os.environ.get("TAG", "v5"); R = 48; BETA, THR, WPROMPT, LAMG = 14.0, 0.6, 3.0, 100.0
KLMIN = 1.0
RHS = [" (", "a", "opl", " ", "1", "0", " +", ")", " b", " \\", "\n", " �", "�", " ="]
SLOTS = torch.load("blk_v4.pt")
IMS = tok.convert_tokens_to_ids("<|im_start|>")
def load2(tname, rname):
    t = json.load(open(f"{tname}.json")); m = json.load(open(f"{tname}_meta.json"))
    Z = np.load(f"read_{rname}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    return dict(t=t, m=m, Z=Z, off=off, cache={}, ids=[tok(x).input_ids for x in t])
DS = {"r2": load2("r2", "r2"), "r5": load2("r5", "r5")}
ON = load2("r46", os.environ.get("ONREAD", "r46v4"))
mapon = collections.defaultdict(dict)
for q, m in enumerate(ON["m"]): mapon[m["ds"]][m["idx"]] = q
KL = {"r2": torch.load("kl_r2.pt"), "r5": torch.load("kl_r5.pt")}
def prompt_end(ib):
    ims = [j for j, t in enumerate(ib) if t == IMS]; return ims[1] + 7
def xin(dd, i, l):
    h = h_in(dd, i, l); return post(l, h, mixer(l, h))
def logits_at(dd, i):
    h = h_in(dd, i, 23); mx, xt, ml = layer_fwd(23, h); return M.model.norm(h + mx + ml) @ E.T
LAB = {}; gcount = collections.Counter()
for dn, dd in DS.items():
    for j in range(0, len(dd["m"]), 2):
        if dd["m"][j]["k"] != "def": continue
        ia, ib = dd["ids"][j], dd["ids"][j + 1]; k = len(ia) - len(ib); fo = first_tok(ib)
        la = logits_at(dd, j)[3 + k:]; kl = KL[dn][j]
        lab = torch.full((len(ib),), -1, dtype=torch.long)
        for t in range(fo - 3, len(kl)):
            if kl[t] < KLMIN: continue
            s = tok.decode([la[t].argmax().item()])
            if s in RHS: lab[t + 3] = RHS.index(s); gcount[s] += 1
        LAB[(dn, j)] = lab
G = [c for c in range(len(RHS)) if gcount[RHS[c]] >= 12]
print("groups", [RHS[c] for c in G], flush=True)
I = torch.eye(1024)
out = {}
for l in range(24):
    t0 = time.time(); Lyr = M.model.layers[l]
    X, T, wt, lab, gid, src, XN = [], [], [], [], [], [], []
    gi = 0
    for dn, dd in DS.items():
        meta = dd["m"]; ids = dd["ids"]
        for j in range(0, len(meta), 2):
            if meta[j]["k"] != "def": continue
            ia, ib = ids[j], ids[j + 1]; k = len(ia) - len(ib); fo = first_tok(ib); pe = prompt_end(ib)
            hD = h_in(dd, j, l); mF, xF, oF = layer_fwd(l, hD)
            hN = h_in(dd, j + 1, l)
            hW = torch.cat([hD[:3], hN[3:fo], hD[fo + k:]])
            mW, xW, oW = layer_fwd(l, hW)
            ps = torch.arange(fo, len(ib))
            Tt = (mF[ps + k] - mW[ps]) + (oF[ps + k] - oW[ps])
            w = 1.0 + WPROMPT * (ps < pe).float()
            xb = post(l, hN, mixer(l, hN)); xv = xin(ON, mapon[dn][j + 1], l)
            for si, xn in enumerate([xb, xv, xW]):
                X.append(xn[ps]); T.append(Tt); wt.append(w); lab.append(LAB[(dn, j)][ps]); gid += [gi] * len(ps); src += [si] * len(ps)
            XN.append(xb[3:fo]); XN.append(xv[3:fo])
            gi += 1
        for j in range(len(meta)):
            if meta[j]["k"] != "ctrl": continue
            XN.append(xin(dd, j, l)[3:]); XN.append(xin(ON, mapon[dn][j], l)[3:])
    X = torch.cat(X); T = torch.cat(T); wt = torch.cat(wt); lab = torch.cat(lab); gid = torch.tensor(gid); src = torch.tensor(src); XN = torch.cat(XN)
    te = gid % 5 == 0; tr = ~te
    # ---- stage 1: "◇ in context" gate + ridge on gated features (controls -> 0), rank R
    Xall = torch.cat([X, XN]); y = torch.cat([torch.ones(len(X)), torch.zeros(len(XN))])
    cw = torch.where(y > 0, 1.0, len(X) / len(XN))
    Dv = torch.linalg.solve((Xall * cw[:, None]).T @ Xall + 10.0 * I, (Xall * cw[:, None]).T @ y)
    bdir = torch.linalg.solve(Xall.T @ Xall + 1.0 * I, Xall.T @ torch.ones(len(Xall)))
    g = BETA * (Dv - THR * bdir)
    sP = torch.nn.functional.silu(X @ g); scale = sP.mean()
    gP = sP / scale; gN = torch.nn.functional.silu(XN @ g) / scale
    ZP = X * gP[:, None]; ZN = XN * gN[:, None]
    def fit(mask):
        Zf = torch.cat([ZP[mask], ZN]); Yf = torch.cat([T[mask], torch.zeros(len(ZN), 1024)])
        ww = torch.cat([wt[mask], torch.full((len(ZN),), float(wt[mask].sum()) / len(ZN) * 0.5)])
        W = torch.linalg.solve((Zf * ww[:, None]).T @ Zf + LAMG * I, (Zf * ww[:, None]).T @ Yf)
        U_, S_, Vh_ = torch.linalg.svd(W); return U_[:, :R], S_[:R, None] * Vh_[:R]
    Up, Dn = fit(tr)
    P = (ZP @ Up) @ Dn
    def rel(m): return round((((P[m] - T[m]) ** 2).sum() / (T[m] ** 2).sum()).item(), 2)
    st1 = {s: rel(te & (src == s)) for s in range(3)}; st1c = rel(te & (lab >= 0))
    Up, Dn = fit(torch.ones(len(X), dtype=torch.bool)); P = (ZP @ Up) @ Dn
    Rr = T - P
    # ---- stage 2: copy-step memory on the residual
    labA = torch.cat([lab, torch.full((len(XN),), -1, dtype=torch.long)])
    RA = torch.cat([Rr, -((ZN @ Up) @ Dn)])        # on negatives: cancel stage-1 leak if any
    trA = torch.cat([tr, torch.ones(len(XN), dtype=torch.bool)])
    gates = []
    for c in G:
        yc = (labA == c).float(); npos = yc.sum()
        w = torch.where(yc > 0, (len(yc) - npos) / npos, 1.0)
        Dc = torch.linalg.solve((Xall * w[:, None]).T @ Xall + 10.0 * I, (Xall * w[:, None]).T @ yc)
        gates.append(BETA * (Dc - THR * bdir))
    Gm = torch.stack(gates)
    A = torch.nn.functional.silu(Xall @ Gm.T) * (Xall @ bdir)[:, None]
    sc = torch.stack([A[labA == c, q].mean() for q, c in enumerate(G)]); A = A / sc
    Vtr = torch.linalg.solve(A[trA].T @ A[trA] + 1e-2 * torch.eye(len(G)), A[trA].T @ RA[trA])
    m = (lab >= 0) & te
    e0 = (T[m] ** 2).sum().item(); e1 = ((Rr[m]) ** 2).sum().item(); e2 = ((Rr[m] - A[:len(X)][m] @ Vtr) ** 2).sum().item()
    Vv = torch.linalg.solve(A.T @ A + 1e-2 * torch.eye(len(G)), A.T @ RA)
    leakN = ((ZN @ Up) @ Dn + A[len(X):] @ Vv).norm(dim=1)
    js = SLOTS[l]["js"]
    out[l] = dict(js=js, gate=torch.cat([g[None].repeat(R, 1), Gm]), up=torch.cat([Up.T, bdir[None].repeat(len(G), 1)]),
                  down=torch.cat([Dn.T / scale, (Vv / sc[:, None]).T], dim=1))
    print(f"L{l:2d} |T'| {T.norm(dim=1).mean():.3f} | gate P p5 {gP.quantile(0.05):.2f} N p99 {gN.quantile(0.99):.3f} | stage1 heldout relerr by src(base,v4,ideal) {st1} copy-steps {st1c} "
          f"| copy-step relerr: stage1 {e1/e0:.2f} -> +memory {e2/e0:.2f} | ctrl leak p99 {leakN.quantile(0.99):.3f} max {leakN.max():.2f} | {time.time()-t0:.0f}s", flush=True)
    torch.save(out, f"blk_{TAG}.pt")
