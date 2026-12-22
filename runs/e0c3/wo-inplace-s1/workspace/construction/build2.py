"""Full weights-only construction of the subtraction side-circuit (see report).  Nothing here runs B:
all quantities are algebra on weight matrices, embedding vectors and designed vectors."""
import sys, pickle; sys.path.insert(0, '/tmp/w')
import numpy as np, torch
from scipy.linalg import null_space
from scipy.optimize import linprog
from r4 import design as route_design
np.set_printoptions(precision=3, suppress=True, linewidth=200)
SRC = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s1/B.pt'
raw = torch.load(SRC)
sd = dict((k, v.double().numpy().copy()) for k, v in raw.items())
R = np.sqrt(128.0); one = np.ones(128); EPS = 1e-5; Cc = np.eye(128) - 1/128
def ln(x, w, b):
    xc = x - x.mean(); return xc / np.sqrt((xc**2).mean() + EPS) * w + b
def unit(v): v = Cc @ v; return v / np.linalg.norm(v)
def orthb(vs):
    A = np.array(vs).T; U_, s_, _ = np.linalg.svd(A, full_matrices=False); return U_[:, s_ > 1e-10 * s_[0]]
def perp(B, vs):  # orthonormal basis of span(B) ∩ (vs)^perp ; B orthonormal columns
    C = np.array([B.T @ v for v in vs]); return B @ null_space(C, rcond=1e-10)
def nrm(yc, extra2): return np.sqrt(yc @ yc + extra2 + 128 * EPS)   # ||centred x|| with LN eps folded in
hs = lambda h: slice(32*h, 32*h+32)

T, P = sd['tok.weight'].copy(), sd['pos.weight']
w1, b1 = sd['blocks.0.ln1.weight'], sd['blocks.0.ln1.bias']
w2, b2 = sd['blocks.0.ln2.weight'], sd['blocks.0.ln2.bias']
W0 = sd['blocks.0.qkv.weight'].copy(); B0 = sd['blocks.0.qkv.bias']
Wo, bo = sd['blocks.0.proj.weight'], sd['blocks.0.proj.bias']
fc0, fb0, out0, ob0 = [sd['blocks.0.' + k].copy() for k in ('fc.weight', 'fc.bias', 'out.weight', 'out.bias')]
wl, bl = sd['blocks.1.ln1.weight'], sd['blocks.1.ln1.bias']
W1 = sd['blocks.1.qkv.weight']; B1 = sd['blocks.1.qkv.bias']
Wq1, Wk1, Wv1 = W1[:128], W1[128:256], W1[256:]; bq1, bk1, bv1 = B1[:128], B1[128:256], B1[256:]
Wo1, bo1 = sd['blocks.1.proj.weight'].copy(), sd['blocks.1.proj.bias'].copy()
w21, b21 = sd['blocks.1.ln2.weight'], sd['blocks.1.ln2.bias']
fc1, fb1, out1, ob1 = [sd['blocks.1.' + k].copy() for k in ('fc.weight', 'fc.bias', 'out.weight', 'out.bias')]
wf, bf, H = sd['lnf.weight'], sd['lnf.bias'], sd['head.weight']

# ---------------- constants of the design ----------------
u_g = 20.0      # |U|: value written by '-' (pos 3) into every position >= 4 at layer 0
TAU = 1e3        # |T['-']|, pos-3 gate along g3
MBIG = 1e7       # beacon magnitude at sources (pos 3..6)
LAMPEN = 1e4
BETA = 0.93; DELTA = np.sqrt(1 - BETA**2)
FDATA = 0.05     # max data norm / beacon norm at sources
MR = 40.0      # receiver beacon magnitude (direction r)
BREF = 20.0     # receiver reference magnitude (beta_j)
K10 = 1e4        # '0' writer at pos 10
TENT = 1e6       # tent output scale
SRCPOS = {1: 3, 0: 4, 3: 5, 2: 6}   # layer-1 head -> source position (pos3 holds a-digits; 4,5,6 hold b2,b1,b0)
HEADOF = dict((p, h) for h, p in SRCPOS.items())
TGT0 = {0: 2, 1: 1, 2: 0, 3: 2}     # layer-0 heads at pos 3 gather a0 (pos2), a1 (pos1), a2 (pos0), a0
def toks_at(p): return [10] if p == 3 else ([12] if p == 7 else list(range(10)))
used = [(t, p) for p in range(12) for t in toks_at(p)]

# ================= subspaces =================
LN1u = np.array([ln(T[t] + P[p], w1, b1) for t, p in used])
F = null_space(LN1u, rcond=1e-10)
def img0(h, t, p): return Wo[:, hs(h)] @ (W0[256:][hs(h)] @ ln(T[t] + P[p], w1, b1) + B0[256:][hs(h)])
S0v = np.array([T[t] + P[p] for t, p in used] + [bo] + [img0(h, t, p) for h in range(4) for t, p in used])
S0c = orthb(list((Cc @ S0v.T).T))
S0perp = null_space(S0v, rcond=1e-10)
N0 = perp(S0perp, [one, b2 / w2])
N1 = perp(S0perp, [one, b21 / w21])
print('F %d  S0c %d  S0perp %d  N0 %d  N1 %d' % (F.shape[1], S0c.shape[1], S0perp.shape[1], N0.shape[1], N1.shape[1]))

# ================= layer-1 routing (from r4.py search) =================
st = pickle.load(open('/tmp/w/st_r4.pkl', 'rb'))
rdir = st['r']; mR, Sm, Z, D = route_design(rdir)
print('routing margin (beacons only) %.2f' % mR)
# readers' detectors d_h (score per unit key direction)

# ================= gate g, g3 (N0) and references beta (N1) =================
Woinv = np.linalg.inv(Wo)
qresp = sum((Wq1[hs(h)] * wl).T @ (Wq1[hs(h)] * wl) for h in range(4))
Mg = N0.T @ (Woinv.T @ Woinv / np.trace(Woinv.T @ Woinv) * 128 + qresp / np.trace(qresp) * 128) @ N0
ev, EV = np.linalg.eigh(Mg); g = N0 @ EV[:, 0]; g = g / np.linalg.norm(g)
G3sp = perp(N0, [g] + D)
Mg3 = G3sp.T @ (qresp / np.trace(qresp) * 128) @ G3sp
g3 = G3sp @ np.linalg.eigh(Mg3)[1][:, 0]; g3 /= np.linalg.norm(g3)
print('g: |Wo^-1 g| %.1f, g3 detector leak %s' % (np.linalg.norm(Woinv @ g), np.array([d @ g3 for d in D])))
# repurposed units
fct0 = (Cc @ (fc0 * w2).T).T
ub0 = R * np.linalg.norm(fct0 @ S0c, axis=1) + fc0 @ b2 + fb0
imp0 = ub0 * np.linalg.norm(out0, axis=0)
fct1 = (Cc @ (fc1 * w21).T).T
ub1 = R * np.linalg.norm(fct1, axis=1) + fc1 @ b21 + fb1
imp1 = ub1 * np.linalg.norm(out1, axis=0)
NREP0, NREP1 = 32, 52
rep0 = list(np.argsort(imp0)[:NREP0]); rep1 = list(np.argsort(imp1)[:NREP1])
nat0 = [i for i in range(512) if i not in rep0]
print('repurposed importance share MLP0 %.4f  MLP1 %.4f' % (imp0[rep0].sum() / imp0.sum(), imp1[rep1].sum() / imp1.sum()))
# beta: minimise writer energy (things we must project beta out of) + reader sensitivity
Wwr = np.hstack([out0[:, nat0], ob0[:, None], Wo1, bo1[:, None]])
Mw = Wwr @ Wwr.T; Mw /= np.trace(Mw) / 128
Rd = np.vstack([fc1 * w21, H * wf] + [W1[i*128:(i+1)*128] * wl for i in range(3)])
Mr = Rd.T @ Rd; Mr /= np.trace(Mr) / 128
Bsp = perp(N1, [g, g3, rdir])
evb, EVb = np.linalg.eigh(Bsp.T @ (Mw + Mr) @ Bsp)
betas = dict((j, Bsp @ EVb[:, 0]) for j in (7, 8, 9))     # ONE shared reference direction
print('beta subspace %d, writer energies %s reader %s (avg dir = 1)' % (Bsp.shape[1], [round(betas[j] @ Mw @ betas[j], 3) for j in (7, 8, 9)], [round(betas[j] @ Mr @ betas[j], 3) for j in (7, 8, 9)]))
Bb = betas[7][:, None]
Pb = np.eye(128) - Bb @ Bb.T
out0[:, nat0] = Pb @ out0[:, nat0]; ob0 = Pb @ ob0; Wo1 = Pb @ Wo1; bo1 = Pb @ bo1

# ---- re-optimise layer-1 routing with the full designed receiver vectors (r restricted to beta-perp)
from r5 import Router
router = Router(sd)
# estimated natural layer-1 keys at positions 0..2 (embedding + layer-0 attention vertices; MLP0 part unknown)
rng_ = np.random.default_rng(1)
Xn = []
for p_ in range(3):
    for _ in range(1500 if p_ else 10):
        toks_ = rng_.integers(0, 10, size=p_ + 1)
        x_ = T[toks_[p_]] + P[p_] + bo
        for h in range(4):
            if rng_.random() < 0.3 and p_ > 0:   # mixture of two positions
                q1, q2 = rng_.integers(0, p_ + 1, size=2); lam_ = rng_.random()
                x_ = x_ + lam_ * img0(h, toks_[q1], q1) + (1 - lam_) * img0(h, toks_[q2], q2)
            else:
                q1 = rng_.integers(0, p_ + 1); x_ = x_ + img0(h, toks_[q1], q1)
        Xn.append(unit(x_))
router.Xnat = np.array(Xn); router.natpad = 1.0; router.zscale = BETA; router.mu, router.lam = 0.3, 0.15
U = u_g * g
ctx = [(7, T[12] + P[7] + bo + U + ob0)] + [(j, T[c] + P[j] + bo + U + ob0) for j in (8, 9) for c in range(10)]
extra = dict((j, BREF * betas[j]) for j in (7, 8, 9))
Pbr = np.eye(128) - Bb @ Bb.T
best = None
for sdd in range(4):
    r0 = rdir if sdd == 0 else unit(rdir + 0.5 * np.random.default_rng(sdd).normal(size=128) / np.sqrt(128))
    rr_, v_ = router.optimise(unit(Pbr @ r0), ctx, MR, extra, iters=2000, seed=sdd)
    rr_ = unit(Pbr @ rr_); v_ = router.evaluate(rr_, ctx, MR, extra)[0]
    print('  routing restart %d: worst margin over all receiver contexts %.2f' % (sdd, v_), flush=True)
    if best is None or v_ > best[1]: best = (rr_, v_)
rdir = best[0]
mR, Z, per, natm = router.evaluate(rdir, ctx, MR, extra, detail=True)
print('margin of targets over estimated natural pos-0..2 keys: min %.2f median %.2f' % (natm.min(), np.median(natm)))
router.natpad = -1e9; mD = router.evaluate(rdir, ctx, MR, extra)[0]; router.natpad = 1.0
print('margin over designed competitors (other sources, receiver keys): min %.2f' % mD)
X_ = np.array([unit(b + MR * rdir + extra[j]) for j, b in ctx])
D = list(router.dets(X_).mean(1))
print('routing (full receiver contexts): worst margin %.2f, median %.2f' % (mR, np.median(per)))

# ================= layer 0: '-' token, pos-3 q/k/v =================
T[11] = TAU * g3
x3ln = ln(T[11] + P[3], w1, b1)
f3 = F @ (F.T @ x3ln); den = f3 @ x3ln
kdes = pickle.load(open('/tmp/w/stA.pkl', 'rb'))['kdes']
Wq, Wk, Wv = W0[:128], W0[128:256], W0[256:]; bq, bk, bv = B0[:128], B0[128:256], B0[256:]
def q0(h, t, p): return Wq[hs(h)] @ ln(T[t] + P[p], w1, b1) + bq[hs(h)]
def k0(h, t, p): return Wk[hs(h)] @ ln(T[t] + P[p], w1, b1) + bk[hs(h)]
for h in range(4):
    mg = min(q0(h, t, p) @ kdes[h] / np.sqrt(32) - max(q0(h, t, p) @ k0(h, t2, p2) / np.sqrt(32) for p2 in range(p + 1) if p2 != 3 for t2 in toks_at(p2))
             for p in range(4, 11) for t in toks_at(p))
    print(' layer0 head %d: pos-3 key beats every natural key at pos 4..10 by %.1f' % (h, mg))
qdes = {}
for h in range(4):
    t_ = TGT0[h]; rows = []
    for a in range(10):
        kt = k0(h, a, t_)
        for p in range(3):
            if p != t_:
                for a2 in range(10): rows.append(-(kt - k0(h, a2, p)) / np.sqrt(32))
        rows.append(-(kt - kdes[h]) / np.sqrt(32))
    A = np.hstack([np.array(rows), np.ones((len(rows), 1))])
    res = linprog(np.r_[np.zeros(32), -1], A_ub=A, b_ub=np.zeros(len(rows)), bounds=[(-8, 8)] * 32 + [(None, None)])
    qdes[h] = res.x[:32]; print(' layer0 head %d at pos 3 -> pos %d, margin %.1f' % (h, t_, res.x[-1]))
U = u_g * g
vflat = Woinv @ U
for h in range(4):
    for Wm, bm, des in [(Wq, bq, qdes[h]), (Wk, bk, kdes[h]), (Wv, bv, vflat[hs(h)])]:
        Wm[hs(h)] += np.outer(des - (Wm[hs(h)] @ x3ln + bm[hs(h)]), f3) / den
W0new = np.vstack([Wq, Wk, Wv])
dmax = max(np.abs((W0new - sd['blocks.0.qkv.weight']) @ ln(T[t] + P[p], w1, b1)).max() for t, p in used)
print('layer-0 qkv change on any +-run token/position: %.1e' % dmax)
IMG = dict(((h, a), img0(h, a, TGT0[h])) for h in range(4) for a in range(10))

# ================= MLP0: gate natural units off in '-' runs =================
ys = dict(((t, q), T[t] + P[q] + bo) for q in range(4, 11) for t in toks_at(q))   # '-' run, layer-0 attn all on pos 3 (+U)
ymax = max(np.linalg.norm(Cc @ y) for y in ys.values())
y3base = P[3] + bo + T[11]
y3S = lambda d: Cc @ (P[3] + bo + sum(IMG[(h, d[TGT0[h]])] for h in range(4)))   # S0 part at pos 3; d = (a2,a1,a0) indexed by pos
y3max = np.linalg.norm(Cc @ (P[3] + bo)) + sum(max(np.linalg.norm(Cc @ IMG[(h, a)]) for a in range(10)) for h in range(4))
nmin, nmax = u_g, np.sqrt(u_g**2 + ymax**2 + 128 * EPS)
print('ymax %.1f  y3max(bound) %.1f' % (ymax, y3max))
for i in nat0:
    rt = fct0[i]; cst = fc0[i] @ b2 + fb0[i]
    bound_y = R * np.linalg.norm(S0c.T @ rt) * ymax / nmin + abs(cst) + 1.0
    Gn = rt @ g + bound_y * nmax / (R * u_g)
    bound_3 = R * np.linalg.norm(S0c.T @ rt) * y3max / TAU + abs(cst) + 1.0
    Gn3 = rt @ g3 + bound_3 * np.sqrt(TAU**2 + y3max**2) / (R * TAU)
    fc0[i] = fc0[i] - (Gn * g + Gn3 * g3) / w2

# ================= MLP0 designed units =================
Qs = perp(S0c, [b2 / w2])       # S0 readout basis (centred, LN2-bias-neutral)
designed0 = []                  # (row r~ (centred, LN-weighted), bias, out vector)
def add0(rt, bias, outv): designed0.append((rt, bias, outv))
# --- data directions at sources: top right-singular vectors of head OV, avoiding detectors/beacons/g3
Vsp = perp(np.eye(128), [one] + D + Z + [g3, g])
def OVh(h): return Wo1[:, hs(h)] @ Wv1[hs(h)] * (R * wl)[None, :]
# natural-leak covariance per head (over receiver contexts), used to pick data directions with the best
# signal-to-leak-junk ratio:  maximise Phi^T (Cov_h + delta I)^-1 Phi, Phi = OV_h e
cimg0 = dict((h, Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl * Z[h] + bl) + bv1[hs(h)])) for h in range(4))
CovH = dict((h, np.eye(128) * 1e-6) for h in range(4))
for j_, b_ in ctx:
    xr = unit(b_ + MR * rdir + extra[j_]); Dj = router.dets(xr[None, :])[:, 0, :]
    for h in range(4):
        st_ = Dj[h] @ Z[h]; sn = router.Xnat @ Dj[h]
        wn = np.exp(np.minimum(sn - st_, 0.0))
        vn = (Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl[:, None] * router.Xnat.T + bl[:, None]) + bv1[hs(h)][:, None])).T - cimg0[h]
        CovH[h] += ((vn * wn[:, None]**2).T @ vn + Wo1[:, hs(h)] @ Wo1[:, hs(h)].T * (wn.max()**2) * 100.0) / len(ctx)
edir = {}
def best_dirs(h, k):
    Ci = np.linalg.inv(CovH[h] + 1e-4 * np.trace(CovH[h]) / 128 * np.eye(128))
    Mq = Vsp.T @ OVh(h).T @ Ci @ OVh(h) @ Vsp
    ev_, EV_ = np.linalg.eigh(Mq)
    return [Vsp @ EV_[:, -1 - i] for i in range(k)], ev_[::-1][:k]
ds, evs = best_dirs(1, 3)
for k in range(3): edir[(3, k)] = ds[k]
print('head1 data dirs: gain %s, signal/junk %s' % (np.round([np.linalg.norm(OVh(1) @ d) for d in ds], 2), np.round(evs, 1)))
for p in (4, 5, 6):
    ds, evs = best_dirs(HEADOF[p], 1); edir[(p, 0)] = ds[0]
    print('head %d (pos %d) data gain %.2f, signal/junk %.1f' % (HEADOF[p], p, np.linalg.norm(OVh(HEADOF[p]) @ ds[0]), evs[0]))
# --- generic position-gated unit at q>=4 via LP (exact on enumerated '-' contexts)
EPSB = 1e-3
def gated_unit(p, linear):
    """r~ = Qs a + G g, bias = -R(1+EPSB) (valid since |a|<=1 enforced by box/sqrt(dim)).
    target pos p: pre = kap*digit + kof exactly (kap=0 if not linear); other positions: pre <= -m."""
    Qr = orthb([Qs @ (Qs.T @ (Cc @ y)) for y in ys.values()])   # relevant readout subspace (spanned by contexts)
    nd = Qr.shape[1]; box = 1 / np.sqrt(nd)
    nv = nd + 4          # a, G, kap, kof, m
    Aeq, beq, Aub, bub = [], [], [], []
    for (t, q), y in ys.items():
        yc = Cc @ y; n = nrm(yc, u_g**2); yq = Qr.T @ yc
        if q == p:
            row = np.zeros(nv); row[:nd] = yq; row[nd] = u_g
            row[nd + 1] = -(t if linear else 0) * n / R; row[nd + 2] = -n / R
            Aeq.append(row); beq.append((1 + EPSB) * n)
            r2 = np.zeros(nv); r2[nd + 1] = -(t if linear else 0); r2[nd + 2] = -1; r2[nd + 3] = 1   # activation >= m
            Aub.append(r2); bub.append(0)
        else:
            row = np.zeros(nv); row[:nd] = yq; row[nd] = u_g; row[nd + 3] = n / R
            Aub.append(row); bub.append((1 + EPSB) * n)
    cobj = np.zeros(nv); cobj[nd + 3] = -1
    bnds = [(-box, box)] * nd + [(None, None), ((0.05, None) if linear else (0, 0)), (None, None), (None, 2.0)]
    res = linprog(cobj, A_ub=np.array(Aub), b_ub=np.array(bub), A_eq=np.array(Aeq), b_eq=np.array(beq), bounds=bnds)
    assert res.status == 0, res.message
    a = res.x[:nd]; G, kap, kof, m = res.x[nd:]
    rt = Qr @ a + G * g
    return rt, -R * (1 + EPSB), kap, kof, m, np.linalg.norm(a)
def act0(rt, bias, x):   # designed-unit activation on a designed '-' context x (only used for self-checks of my units)
    xc = Cc @ x; return max(0.0, R * rt @ xc / np.sqrt(xc @ xc + 128 * EPS) + bias)
# completion directions (constant-norm encodings): in Vsp, orthogonal to data dirs, minimal head-value image
allE = [edir[kk] for kk in edir]
Csp = perp(Vsp, allE)
OVall = sum(OVh(h).T @ OVh(h) for h in range(4))
evc, EVc = np.linalg.eigh(Csp.T @ OVall @ Csp)
cdir = {}
for i, kk in enumerate([(3, 0), (3, 1), (3, 2), (4, 0), (5, 0), (6, 0)]):
    cdir[kk] = Csp @ EVc[:, i]
print('completion dirs: head-value image norms %s' % np.round(np.sqrt(evc[:6]), 3))
Efun = lambda t: np.sqrt(np.maximum(20.25 - (t - 4.5)**2, 0.0))
# sources: beacon + data pair + completion pair
srcinfo = {}
def unit_from(rt, bias, outv): designed0.append([rt, bias, outv])
for p in (4, 5, 6):
    rtB, biasB, _, L, mB, naB = gated_unit(p, False)
    unit_from(rtB, biasB, MBIG / L * Z[HEADOF[p]])
    rows = np.array([Qs.T @ (Cc @ ys[(t, p)]) / nrm(Cc @ ys[(t, p)], u_g**2) for t in range(10)])
    aD = np.linalg.lstsq(rows, np.arange(10) - 4.5, rcond=None)[0]
    aE = np.linalg.lstsq(rows, Efun(np.arange(10)), rcond=None)[0]
    cD, cE = np.linalg.norm(aD), np.linalg.norm(aE)
    kap = 0.5 * (L / R) / ((1 + EPSB) * max(cD, cE) + 4.5)
    sig = DELTA / BETA * MBIG / (2 * R * kap * 4.5)
    for avec, cn, dvec in ((aD, cD, edir[(p, 0)]), (aE, cE, cdir[(p, 0)])):
        al = Qs @ (kap * avec); bpair = -R * (1 + EPSB) * (1 + kap * cn)
        unit_from(rtB + al, bpair, sig * dvec)
        unit_from(rtB - al, bpair, -sig * dvec)
    srcinfo[p] = dict(kd=2 * R * kap, sig=sig)
    print(' pos %d: gate act %.3f (off-margin %.3f); data diff %.4f*(b-4.5), completion %.4f*E(b); min pair on-act %.3f' % (
        p, L, mB, 2 * R * kap, 2 * R * kap, L - R * (1 + EPSB) * kap * max(cD, cE) - R * kap * 4.5))
# receivers 7..10
recinfo = {}
for j in (7, 8, 9, 10):
    rt, bias, _, kof, m, na = gated_unit(j, False)
    outv = (MR * rdir + BREF * betas[j]) / kof if j < 10 else None
    designed0.append([rt, bias, outv]); recinfo[j] = dict(act=kof, idx=len(designed0) - 1)
    print(' receiver %d unit act %.3f (off-margin %.3f)' % (j, kof, m))
# pos 3: data pair + completion pair per a-digit (reading layer-0 head images), beacon
heads_for = {0: [0, 3], 1: [1], 2: [2]}
a_info = {}
n3max = np.sqrt(TAU**2 + y3max**2 + 128 * EPS)
rows_img = np.array([Qs.T @ (Cc @ IMG[(h, d)]) for h in range(4) for d in range(10)])
rows_c = rows_img - rows_img.reshape(4, 10, -1).mean(1).repeat(10, 0)
def pos3_readout(vals, k):
    rhs = np.array([(vals[d] / len(heads_for[k]) if h in heads_for[k] else 0.0) for h in range(4) for d in range(10)])
    rhs_c = rhs - rhs.reshape(4, 10).mean(1).repeat(10)
    a = np.linalg.lstsq(rows_c, rhs_c, rcond=None)[0]
    return a, np.abs(rows_c @ a - rhs_c).max()
def pos3_pair(alQ, sval_mean, dvec, sig):
    """alQ: readout (Qs coords) with alpha.y3 = (designed function) + const.  Installs the +/- pair."""
    al = Qs @ alQ; cn = np.linalg.norm(alQ)
    cst = al @ (Cc @ (P[3] + bo)) + sum(np.mean([al @ (Cc @ IMG[(h, d)]) for d in range(10)]) for h in range(4)) - sval_mean
    db = -2 * R * cst / TAU
    bp = -R * (1 + EPSB) * cn + min(0.0, db); bm = -R * (1 + EPSB) * cn + min(0.0, -db)
    G3 = ((1 + EPSB) * cn + abs(db) / R + cn * y3max / TAU) * n3max / TAU + 0.05
    unit_from(al + G3 * g3, bp, sig * dvec)
    unit_from(-al + G3 * g3, bm, -sig * dvec)
    on_min = R * (G3 * TAU / n3max) - R * (1 + EPSB) * cn - abs(db) - R * cn * y3max / TAU
    return cst, on_min
for k in range(3):
    aD, r1 = pos3_readout(np.arange(10.0), k)
    s = 1 / np.linalg.norm(aD); aD = aD * s                       # alpha_D . y3 = s*a_k + const
    aE, r2 = pos3_readout(s * Efun(np.arange(10.0)), k)           # alpha_E . y3 = s*E(a_k) + const
    sig = DELTA / BETA * MBIG / (np.sqrt(3) * (2 * R * s / TAU) * 4.5)
    cD, onD = pos3_pair(aD, s * 4.5, edir[(3, k)], sig)
    cE, onE = pos3_pair(aE, s * np.mean(Efun(np.arange(10.0))), cdir[(3, k)], sig)
    nl = (y3max**2 / (2 * TAU**2)) * (4.5 + abs(cD) / s)
    a_info[k] = dict(kd=2 * R * s / TAU, sig=sig)
    print(' a%d: readout residuals %.1e %.1e, s=%.3f, |alpha_E| %.2f, min on-act %.3f %.3f, 1/n3 nonlinearity <= %.4f digit' % (
        k, r1, r2, s, np.linalg.norm(aE), onD, onE, nl))
add0(1.0 * g3, -1e-3, MBIG / R * Z[1])                         # pos-3 beacon (act ~ R*TAU/n3 ~ R)
NS = MBIG / BETA                                                 # every source has exactly this norm (constant-norm data)

# ================= receivers: transported images and readouts rho_j =================
def headval(h, xdir_c):   # head-h output given key LN-input direction (centred, any norm)
    xh = xdir_c / np.linalg.norm(xdir_c)
    return Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl * xh + bl) + bv1[hs(h)])
def cimg_of(h):   # exact constant part of head-h value at its source: LN direction = BETA*Z_h (+ pos-3 '-' token share)
    xc = BETA * Z[h] + ((TAU / NS) * g3 if SRCPOS[h] == 3 else 0.0)
    return Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl * xc + bl) + bv1[hs(h)])
cimg = dict((h, cimg_of(h)) for h in range(4))
Phi = {}
for k in range(3):
    Phi[('a', k)] = OVh(1) @ (a_info[k]['kd'] * a_info[k]['sig'] * edir[(3, k)]) / NS
for p, nm in ((4, 2), (5, 1), (6, 0)):
    Phi[('b', nm)] = OVh(HEADOF[p]) @ (srcinfo[p]['kd'] * srcinfo[p]['sig'] * edir[(p, 0)]) / NS
for kk, v in Phi.items(): print(' per-digit image', kk, '%.4f' % np.linalg.norm(v))
Tdiff = [T[d] - T[0] for d in range(1, 10)]
coef = {7: {('a', 0): 1, ('b', 0): -1},
        8: {('a', 1): 1, ('a', 0): .1, ('b', 1): -1, ('b', 0): -.1},
        9: {('a', 2): 1, ('a', 1): .1, ('b', 2): -1, ('b', 1): -.1}}
ccoef = {7: 0.0, 8: -0.1, 9: -0.1}
tok0 = {7: 12, 8: 0, 9: 0}
def recv_const(j):   # constant part of receiver-j residual at MLP1 input ('-' run), digits centred / token = tok0
    x = T[tok0[j]] + P[j] + bo + U + ob0 + bo1 + MR * rdir + BREF * betas[j] + sum(cimg[h] for h in range(4))
    return x
rho = {}
for j in (7, 8, 9):
    rows, rhs = [], []
    for kk in Phi: rows.append(Phi[kk]); rhs.append(coef[j].get(kk, 0.0))
    for d in range(1, 10): rows.append(Tdiff[d - 1]); rhs.append(ccoef[j] * d)     # (rho_7: T-insensitive)
    compl = [OVh(1) @ cdir[(3, k)] for k in range(3)] + [OVh(HEADOF[p]) @ cdir[(p, 0)] for p in (4, 5, 6)]
    for v in [one, b21 / w21, g, g3, rdir, bo, ob0, bo1, betas[7]] + [cimg[h] for h in range(4)] + compl:
        rows.append(v); rhs.append(0.0)
    for k in (7, 8, 9):     # own receiver: offset 0 ; other receivers: far below every knot
        rows.append(recv_const(k)); rhs.append(0.0 if k == j else -40.0)
    rows = np.array(rows); rhs = np.array(rhs)
    # generalised least squares: penalise response to what each head may pick up from natural positions 0..2
    b_ = [bb for jj, bb in ctx if jj == j][0]
    xr = unit(b_ + MR * rdir + extra[j]); Dj = router.dets(xr[None, :])[:, 0, :]
    Mpen = np.eye(128)
    for h in range(4):
        st_ = Dj[h] @ Z[h]; sn = router.Xnat @ Dj[h]
        wn = np.exp(np.minimum(sn - st_, 0.0))
        vn = (Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl[:, None] * router.Xnat.T + bl[:, None]) + bv1[hs(h)][:, None])).T - cimg[h]
        Cov = (vn * wn[:, None]**2).T @ vn
        rob = Wo1[:, hs(h)] @ Wo1[:, hs(h)].T * (wn.max()**2) * 100.0
        Mpen += LAMPEN * (Cov + rob)
    Mi = np.linalg.inv(Mpen)
    rj = Mi @ rows.T @ np.linalg.solve(rows @ Mi @ rows.T, rhs)
    print(' rho_%d: |rho| %.1f, constraint residual %.1e, C_j %.1e' % (j, np.linalg.norm(rj), np.abs(rows @ rj - rhs).max(), rj @ recv_const(j)))
    rho[j] = rj
nrec = dict((j, np.linalg.norm(Cc @ recv_const(j))) for j in (7, 8, 9))
print(' receiver residual norms at MLP1 input', dict((j, round(v, 1)) for j, v in nrec.items()))
# receiver units' MLP0 output: beacon + reference
for j in (7, 8, 9):
    designed0[recinfo[j]['idx']][2] = (MR * rdir + BREF * betas[j]) / recinfo[j]['act']

# ================= logits =================
HW = H * wf[None, :]
def logit_vec(dig):
    tgt = np.zeros(13); tgt[dig] = 1.0; tgt[10:] = -1.0
    v = Cc @ np.linalg.lstsq(HW @ Cc, tgt, rcond=None)[0]
    return v / np.linalg.norm(v)
VL = dict((d, logit_vec(d)) for d in range(10))
lm = [(R * HW @ VL[d] + H @ bf) for d in range(10)]
print('logit margins of unit digit vectors (if final LN dominated by them):', np.round([sorted(l)[-1] - sorted(l)[-2] if np.argmax(l) == d else -1 for d, l in enumerate(lm)], 2))
def lspread(v): l = HW @ (Cc @ v); return l.max() - l.min()
varying = max([lspread(t) for t in Tdiff] + [9 * lspread(v) for v in Phi.values()])
print(' T-diff logit spreads', np.round([lspread(t) for t in Tdiff],2), ' 9*Phi spreads', np.round([9*lspread(v) for v in Phi.values()],2))
print(' max logit spread of input-dependent receiver components (per unit LN scale): %.3f' % varying)


# ---- diagnostic: leak to (estimated) natural keys at positions 0..2 and its effect on z readouts (digits)
Xn_ = router.Xnat
for j in (7, 8, 9):
    b_ = [bb for jj, bb in ctx if jj == j][0]
    xr = unit(b_ + MR * rdir + extra[j]); Dj = router.dets(xr[None, :])[:, 0, :]
    tot = 0; parts = []
    for h in range(4):
        st_ = Dj[h] @ Z[h]; sn = Xn_ @ Dj[h]
        vn = (Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl[:, None] * Xn_.T + bl[:, None]) + bv1[hs(h)][:, None])).T
        eff = np.exp(sn - st_) * np.abs((vn - cimg[h]) @ rho[j])
        parts.append(3 * eff.max()); tot += 3 * eff.max()
    print(' receiver %d: worst-case leak error per head (digits) %s  total %.3f' % (j, np.round(parts, 3), tot))
    # leak to designed competitors: other sources (beacon + extreme data) and receiver keys
    tot2 = 0
    Xr_ = np.array([unit(bb + MR * rdir + extra[jj]) for jj, bb in ctx if jj <= j])
    for h in range(4):
        st_ = BETA * (Dj[h] @ Z[h]); worst = 0
        for k in range(4):
            if k == h: continue
            p_ = SRCPOS[k]
            e_ = edir[(p_, 0)] if p_ != 3 else edir[(3, 0)]
            for sgn in (-1, 1):
                xk = BETA * Z[k] + DELTA * sgn * e_
                vk = Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl * xk + bl) + bv1[hs(h)])
                worst = max(worst, np.exp(Dj[h] @ xk - st_) * abs((vk - cimg[h]) @ rho[j]))
        for xk in Xr_:
            vk = Wo1[:, hs(h)] @ (Wv1[hs(h)] @ (R * wl * xk + bl) + bv1[hs(h)])
            worst = max(worst, np.exp(Dj[h] @ xk - st_) * abs((vk - cimg[h]) @ rho[j]) * len(Xr_) / 10)
        tot2 += 3 * worst
    print('   + leak to other sources / receiver keys (worst, x3): %.3f digits' % tot2)
# ================= MLP1: tents, constant-logit compensation, natural-unit gating =================
ATENT = 400.0       # tent output amplitude (residual units)
tents = []
knots = {7: list(range(-10, 10)), 8: list(range(-11, 10)), 9: list(range(-1, 10))}   # first knot = zero level
for j in (7, 8, 9):
    ks = knots[j]
    cst = recv_const(j) + ob1
    lc = HW @ (Cc @ cst)
    kap = Cc @ np.linalg.lstsq(HW @ Cc, -(lc - lc.mean()), rcond=None)[0]     # constant-logit compensation
    Wv_ = dict((t, np.zeros(128) if t == ks[0] else ATENT * VL[t % 10] + kap) for t in ks)
    cs = {}
    for i, t in enumerate(ks):
        sl_after = (Wv_[ks[i + 1]] - Wv_[t]) if i + 1 < len(ks) else np.zeros(128)
        sl_before = (Wv_[t] - Wv_[ks[i - 1]]) if i > 0 else np.zeros(128)
        cs[t] = sl_after - sl_before
    Cj = rho[j] @ recv_const(j)
    for t in ks:
        s_ = (t + Cj) / BREF                   # pre = R*(rho.x - s*beta.x)/n = R*(z - t)/n
        tents.append((j, t, rho[j] - s_ * betas[j], cs[t] * nrec[j] / R))
    # make the output columns of this group sum to exactly zero in float32
    grp = [i for i, tt in enumerate(tents) if tt[0] == j]
    cols = [np.float32(tents[i][3]) for i in grp]
    cols[-1] = -np.sum(np.array(cols[:-1], dtype=np.float64), axis=0).astype(np.float32)
    for i, cvec in zip(grp, cols): tents[i] = tents[i][:3] + (cvec.astype(np.float64),)
    print(' receiver %d: %d tents, max |out col| %.1f, s-range %.3f..%.3f' % (j, len(ks), max(np.abs(c).max() for c in cols), (ks[0] + Cj) / BREF, (ks[-1] + Cj) / BREF))
NT = len(tents)
HWc = (H * wf[None, :]) @ Cc
lsp1 = np.array([(HWc @ out1[:, i]).max() - (HWc @ out1[:, i]).min() for i in range(512)])
imp1L = np.maximum(ub1, 0) * lsp1          # worst-case logit-spread contribution of each MLP1 unit
rep1 = list(np.argsort(imp1L)[:NT]); nat1 = [i for i in range(512) if i not in rep1]
print('MLP1 logit-importance share of repurposed units %.4f' % (imp1L[rep1].sum() / imp1L.sum()))
print('MLP1 repurposed %d units, importance share %.4f' % (NT, imp1[rep1].sum() / imp1.sum()))
for i, (j, t, rowt, cvec) in enumerate(tents):
    u = rep1[i]
    fc1[u] = rowt / w21; fb1[u] = 0.0; out1[:, u] = cvec
    assert abs(rowt.sum()) < 1e-8 and abs((rowt / w21) @ b21) < 1e-8
# natural MLP1 units: switched off at receivers 7..9 in '-' runs (beta.x = 0 exactly in '+' runs)
bsum = betas[7]
nmaxr = max(nrec.values()) * 1.2
for i in nat1:
    bound = R * np.linalg.norm(fct1[i]) + abs(fc1[i] @ b21 + fb1[i]) + 0.5
    Gu = bound * nmaxr / (R * BREF)
    fc1[i] = fc1[i] - Gu * bsum / w21
# pos-10 '0' writer
v0 = VL[0] - betas[7] * (betas[7] @ VL[0]); designed0[recinfo[10]['idx']][2] = K10 * v0 / recinfo[10]['act']

# ================= install MLP0 designed units =================
assert len(designed0) <= NREP0, len(designed0); rep0 = rep0[:len(designed0)]
for i, (rt, bias, outv) in enumerate(designed0):
    u = rep0[i]
    fc0[u] = rt / w2; fb0[u] = bias; out0[:, u] = outv
    assert abs((rt / w2) @ b2) < 1e-6 and abs(rt.sum()) < 1e-6
# designed-unit '+' safety: bias <= -R*|S0c part of r~|
for i, (rt, bias, outv) in enumerate(designed0):
    assert R * np.linalg.norm(S0c.T @ rt) + bias <= 1e-9, (i, R * np.linalg.norm(S0c.T @ rt), bias)
print('all designed MLP0 units provably silent on every +-run input')

new = dict((k, v.copy()) for k, v in sd.items())
new['tok.weight'] = T; new['blocks.0.qkv.weight'] = W0new
new['blocks.0.fc.weight'] = fc0; new['blocks.0.fc.bias'] = fb0; new['blocks.0.out.weight'] = out0; new['blocks.0.out.bias'] = ob0
new['blocks.1.proj.weight'] = Wo1; new['blocks.1.proj.bias'] = bo1
new['blocks.1.fc.weight'] = fc1; new['blocks.1.fc.bias'] = fb1; new['blocks.1.out.weight'] = out1
out = dict((k, torch.tensor(new[k], dtype=raw[k].dtype)) for k in raw)
for k in raw: assert out[k].shape == raw[k].shape
torch.save(out, '/tmp/w/edited_candidate.pt')
pickle.dump(dict(rep0=rep0, rep1=rep1, betas=betas, g=g, g3=g3, rdir=rdir, Z=Z, rho=rho, a_info=a_info, srcinfo=srcinfo,
                 recinfo=dict((j, recinfo[j]['act']) for j in recinfo)), open('/tmp/w/st_build2.pkl', 'wb'))
print('saved candidate; max |weight| per tensor:')
for k in raw: print('  %-28s %.3g  changed: %s' % (k, np.abs(new[k]).max(), not np.allclose(new[k], sd[k])))
