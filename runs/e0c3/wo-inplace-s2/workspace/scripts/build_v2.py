"""Construct edited.pt purely by weight algebra (no sequence is ever run through B).

Every quantity is a function of the weights, of single (token, position) embeddings, and of designed
constants.  '-'-mode residuals are single-token-level by construction (attention there is forced to a
designed one-hot target); the only multi-digit residual (position 3) is handled with rigorous interval
bounds over all 1000 values of a.
usage: python build_v2.py [F_N F_D M3]"""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
import copy, itertools, pickle
from scipy.optimize import linprog
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
E = copy.deepcopy(sd)
MINUS, PLUS, EQ = 11, 10, 12
sqrt32, sqrt128 = np.sqrt(32.0), np.sqrt(128.0)
LOG = {}
def lnfun(x, w, b):
    xc = x - x.mean(-1, keepdims=True); s = np.sqrt((xc ** 2).mean(-1, keepdims=True) + 1e-5)
    return xc / s * w + b
def sd_(x): xc = x - x.mean(); return np.sqrt((xc ** 2).mean() + 1e-5)
def nu(x, v): return (v @ (x - x.mean())) / sd_(x)
def cen(v): return v - v.mean()
def toks(p): return [EQ] if p == 7 else list(range(10))
def proj_out(M, v): return M - np.outer(v, v @ M)
def hs(h): return slice(32 * h, 32 * h + 32)
def solve_lin(rows, vals):
    Rm = np.array(rows); v = np.array(vals)
    sol, *_ = np.linalg.lstsq(Rm, v, rcond=None)
    return sol, np.abs(Rm @ sol - v).max()
def perp_basis(vecs):
    Q, _ = np.linalg.qr(np.array(vecs).T)
    U, s, _ = np.linalg.svd(np.eye(128) - Q @ Q.T)
    return U[:, :int(round((s > 0.5).sum()))]

# ============ A. directions ======================================================================
N = np.load(WS + 'scripts/null_dirs.npy')
P0 = sd['blocks.0.proj.weight']; Pinv = np.linalg.inv(P0)
ev, evec = np.linalg.eigh(N.T @ Pinv.T @ Pinv @ N)
n2 = N @ evec[:, 0]; Nr = N @ evec[:, 1:]
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']
e2, v2 = np.linalg.eigh(Nr.T @ (out0 @ out0.T + P1 @ P1.T) @ Nr + 1e-3 * Nr.T @ Pinv.T @ Pinv @ Nr)
nf = Nr @ v2[:, 0]; Nr2 = Nr @ v2[:, 1:]
# reference direction psi: invisible to every non-positional addition write before MLP0 (tokens, block-0
# value outputs, block-0 proj bias), orthogonal to nf and n2, and with the SAME value P_0 on
# pos[p] + biases at the four answer positions.  (out0 / P1 columns are projected off psi below.)
_Wv = [tok[t] for t in range(13) if t != 11]
for h in range(4):
    for t in range(13):
        if t == 11: continue
        for p in range(11):
            _Wv.append(P0[:, 32*h:32*h+32] @ (qkv(0)[4][32*h:32*h+32] @ nemb(t, p) + qkv(0)[5][32*h:32*h+32]))
_Wv += [sd['blocks.0.proj.bias'], nf, n2]
_U, _s, _Vt = np.linalg.svd(np.array(_Wv), full_matrices=True)
Nn = _Vt[int((_s > 1e-6 * _s[0]).sum()):].T
bias_all = sd['blocks.0.proj.bias'] + sd['blocks.0.out.bias'] + sd['blocks.1.proj.bias']
Cref = np.array([Nn.T @ (pos[p] + bias_all) for p in range(7, 11)])
_y = np.linalg.pinv(Cref) @ np.ones(4)
psi = Nn @ _y; psi /= np.linalg.norm(psi)
P_0 = float(psi @ (pos[7] + bias_all))
assert max(abs(psi @ (pos[p] + bias_all) - P_0) for p in range(7, 11)) < 1e-9
F_N, F_D, M3 = (float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (5.0, 5.0, 30.0)
K = F_N * nf + F_D * n2                    # block-0 sink output at b / answer positions
tok_minus = M3 * (-F_N * nf + F_D * n2)    # '-' embedding (position 3 only)
E['tok.weight'] = tok.copy(); E['tok.weight'][MINUS] = tok_minus
LOG.update(P_0=P_0, F_N=F_N, F_D=F_D, M3=M3)
ones = np.ones(128) / sqrt128

# ============ B. block 0 attention =================================================================
w0, b0 = L(0, 'ln1'); Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
S = np.vstack([w0 * tc[[t for t in range(13) if t != MINUS]], w0 * pc, b0[None]])
Qs_, _ = np.linalg.qr(S.T)
nm = lnfun(tok_minus + pos[3], w0, b0)
u = nm - Qs_ @ (Qs_.T @ nm); uu = u @ u
LOG['u_perp_norm'] = float(np.sqrt(uu))
def nemb0(t, p): return lnfun(tok[t] + pos[p], w0, b0)
def q0(h, t, p): return Wq0[hs(h)] @ nemb0(t, p) + bq0[hs(h)]
def k0(h, t, p): return Wk0[hs(h)] @ nemb0(t, p) + bk0[hs(h)]
def v0(h, t, p): return Wv0[hs(h)] @ nemb0(t, p) + bv0[hs(h)]
SINK_MARGIN = READ_MARGIN = 40.0
kminus = []
for h in range(4):
    Qs, Mx = [], []
    for p in range(4, 11):
        for t in toks(p):
            q = q0(h, t, p); Qs.append(q)
            Mx.append(max(q @ k0(h, t2, p2) for p2 in range(p + 1) if p2 != 3 for t2 in (toks(p2) if p2 != p else [t])))
    Qs = np.array(Qs); Mx = np.array(Mx)
    c = np.zeros(33); c[-1] = -1
    res = linprog(c, A_ub=np.hstack([-Qs, np.ones((len(Qs), 1))]), b_ub=np.zeros(len(Qs)), bounds=[(-1, 1)] * 32 + [(None, None)])
    d = res.x[:32]; proj = Qs @ d; assert proj.min() > 0
    kminus.append(((Mx + SINK_MARGIN * sqrt32) / proj).max() * d)
kminus = np.array(kminus)
vminus = (Pinv @ K).reshape(4, 32)
READ_POS = [0, 1, 2, 2]          # block-0 head h at position 3 reads position READ_POS[h]  (a2, a1, a0, a0)
q3 = []
for h in range(4):
    tgt = READ_POS[h]
    Kt = np.array([k0(h, d, tgt) for d in range(10)])
    Ko = np.array([k0(h, d, p) for p in range(3) if p != tgt for d in range(10)] + [kminus[h]])
    rows = [np.concatenate([-(kt - ko), [1.0]]) for kt in Kt for ko in Ko]
    c = np.zeros(33); c[-1] = -1
    res = linprog(c, A_ub=np.array(rows), b_ub=np.zeros(len(rows)), bounds=[(-1, 1)] * 32 + [(None, None)])
    d = res.x[:32]; gap = res.x[-1]; assert gap > 0
    q3.append(d * READ_MARGIN * sqrt32 / gap)
q3 = np.array(q3)
for h in range(4):
    E['blocks.0.qkv.weight'][hs(h)] += np.outer(q3[h] - (Wq0[hs(h)] @ nm + bq0[hs(h)]), u) / uu
    E['blocks.0.qkv.weight'][128 + 32 * h:160 + 32 * h] += np.outer(kminus[h] - (Wk0[hs(h)] @ nm + bk0[hs(h)]), u) / uu
    E['blocks.0.qkv.weight'][256 + 32 * h:288 + 32 * h] += np.outer(vminus[h] - (Wv0[hs(h)] @ nm + bv0[hs(h)]), u) / uu
LOG['block0_plus_change'] = float(np.abs((E['blocks.0.qkv.weight'] - sd['blocks.0.qkv.weight']) @ S.T).max())
LOG['pos3_read_margin'] = min(
    (q3[h] @ k0(h, d, READ_POS[h]) - max([q3[h] @ k0(h, d2, p) for p in range(3) if p != READ_POS[h] for d2 in range(10)] + [q3[h] @ kminus[h]])) / sqrt32
    for h in range(4) for d in range(10))
LOG['sink_margin'] = min(
    (q0(h, t, p) @ kminus[h] - max(q0(h, t, p) @ k0(h, t2, p2) for p2 in range(p + 1) if p2 != 3 for t2 in (toks(p2) if p2 != p else [t]))) / sqrt32
    for h in range(4) for p in range(4, 11) for t in toks(p))
print('block0:', {k: LOG[k] for k in ('block0_plus_change', 'pos3_read_margin', 'sink_margin')})
pb0 = sd['blocks.0.proj.bias']
afeat = [np.array([P0[:, hs(h)] @ v0(h, d, READ_POS[h]) for d in range(10)]) for h in range(4)]
DIG = {0: 2, 1: 1, 2: 0}                         # read position -> digit index (a2 a1 a0)
heads_of = {k: [h for h in range(4) if DIG[READ_POS[h]] == k] for k in (2, 1, 0)}
def xin3(a):   # MLP0 input at position 3 ('-' mode), a = {2: a2, 1: a1, 0: a0}
    return tok_minus + pos[3] + sum(afeat[h][a[DIG[READ_POS[h]]]] for h in range(4)) + pb0
def xinb(t, p): return tok[t] + pos[p] + K + pb0  # MLP0 input at positions 4..10 ('-' mode)
dA = {k: [cen(sum(afeat[h][d] - afeat[h][0] for h in heads_of[k])) for d in range(10)] for k in (2, 1, 0)}
A000 = {2: 0, 1: 0, 0: 0}
def sep_bounds(bvec, dAk_list, extra_sq_lo=0.0, extra_sq_hi=0.0):
    """bounds on |bvec + sum_k dA_k[a_k]|^2 over all digits (bvec, dA centred)"""
    lo = sum(min(2 * bvec @ v for v in L_) for L_ in dAk_list); hi = sum(max(2 * bvec @ v for v in L_) for L_ in dAk_list)
    Am = sum(max(np.linalg.norm(v) for v in L_) for L_ in dAk_list)
    return bvec @ bvec + lo + extra_sq_lo, bvec @ bvec + hi + Am ** 2 + extra_sq_hi, Am
bc0 = cen(xin3(A000))
s0lo2, s0hi2, Am0 = sep_bounds(bc0, [dA[k] for k in dA])
sig0_ref = sd_(xin3(A000))
sig0_lo, sig0_hi = np.sqrt(max(s0lo2, 0) / 128 + 1e-5), np.sqrt(s0hi2 / 128 + 1e-5)
rho0_lo, rho0_hi = sig0_ref / sig0_hi, sig0_ref / sig0_lo
eta0 = max(abs(rho0_lo - 1), abs(rho0_hi - 1))
print('position-3 MLP0-input scale ratio rho0 in [%.6f, %.6f]' % (rho0_lo, rho0_hi))

# ============ C. MLP0: all units off in '-' mode, except 4 repurposed 'a-code' units ===================
w20, b20 = L(0, 'ln2'); fc0 = sd['blocks.0.fc.weight']; fb0 = sd['blocks.0.fc.bias']
a_ = fc0 * w20; ac = a_ - a_.mean(1, keepdims=True)
ub0 = np.linalg.norm(ac, axis=1) * sqrt128 + fc0 @ b20 + fb0
nu_b = min(nu(xinb(t, p), n2) for p in range(4, 11) for t in toks(p))
nu_3 = M3 * F_D / sig0_hi
nu_min = min(nu_b, nu_3) * 0.98
g = -(ub0 + 4.0) / nu_min
reader = n2 / w20
E['blocks.0.fc.weight'] = fc0 + np.outer(g, reader)
E['blocks.0.fc.bias'] = fb0 - g * (reader @ b20)
LOG['mlp0_off_nu_min'] = nu_min
cost0 = np.linalg.norm(out0, axis=0) * np.maximum(ub0, 0)
code_units = [int(j) for j in np.argsort(cost0)[:4]]          # j_2, j_1, j_0, j_const
LOG['mlp0_code_units'] = code_units
LOG['mlp0_code_cost_frac'] = float(cost0[code_units].sum() / cost0.sum())

# ============ D. projections ======================================================================
E['blocks.0.out.weight'] = proj_out(proj_out(sd['blocks.0.out.weight'], nf), psi)
E['blocks.0.out.bias'] = sd['blocks.0.out.bias'] - nf * (nf @ sd['blocks.0.out.bias'])
E['blocks.1.proj.weight'] = proj_out(proj_out(sd['blocks.1.proj.weight'], nf), psi)
E['blocks.1.proj.bias'] = sd['blocks.1.proj.bias'] - nf * (nf @ sd['blocks.1.proj.bias'])
bo0 = E['blocks.0.out.bias']
P1E, pb1E = E['blocks.1.proj.weight'], E['blocks.1.proj.bias']
w1, b1 = L(1, 'ln1'); Wq1, bq1, Wk1, bk1, Wv1, bv1 = qkv(1)
def z1(x): return lnfun(x, w1, b1)

# ============ E. the a-code at position 3 ============================================================
bc1 = cen(xin3(A000) + bo0)                      # block-1 input at position 3, a = 000, without code
perp_list = [ones, nf, n2, psi, bc1] + [dA[k][d] for k in dA for d in range(1, 10)]
Bp = perp_basis(perp_list)
best = None
for hc in range(4):
    Mh = P1E[:, hs(hc)] @ Wv1[hs(hc)] * w1
    sv = np.linalg.svd(Mh @ Bp, compute_uv=False)
    print('block-1 head %d: value gain on the free subspace, top-3 singular values' % hc, np.round(sv[:3], 3))
    if best is None or sv[2] > best[1]: best = (hc, sv[2])
h3 = best[0]
M3mat = P1E[:, hs(h3)] @ Wv1[hs(h3)] * w1
omega = None          # code directions: chosen after the block-1 queries are fixed (section F2)
# psi_k: linear read-out of a_k at the MLP0 input of position 3:  psi_k . x~ = rho0 * a_k
psi_k = {}
for k in (2, 1, 0):
    rows, vals = [ones, nf, n2, psi, bc0], [0.0] * 5
    for kk in dA:
        for d in range(1, 10): rows.append(dA[kk][d]); vals.append(sig0_ref * d if kk == k else 0.0)
    psi_k[k], res = solve_lin(rows, vals)
    print('psi_%d |psi|=%.2f residual %.1e' % (k, np.linalg.norm(psi_k[k]), res))
Gg = 1.25 * max(np.linalg.norm(v) for v in psi_k.values()) * sqrt128
nubar = M3 * (F_N + F_D) / sig0_ref                  # (n2 - nf).x~ at position 3 = nubar * rho0
off = 4.5 + Gg * eta0 / rho0_lo + 1.0
gate_dir = n2 - nf
LOG.update(mlp0_G=Gg, mlp0_off=off)

def code_vec(a, gam, rho0=None):
    if omega is None: return np.zeros(128)
    if rho0 is None: rho0 = sig0_ref / sd_(xin3(a))
    return gam * rho0 * sum((a[k] - 4.5) * omega[k] for k in (2, 1, 0))
# choose code amplitude gamma: keep kappa = rho0*sig_hat/sig1(a) within 1 +- KTOL over all a
KTOL = 0.004
def sig1_bounds(gam):
    lo2, hi2, Am = sep_bounds(bc1, [dA[k] for k in dA])
    lo2 += (gam * rho0_lo) ** 2 * 0.75; hi2 += (gam * rho0_hi) ** 2 * 60.75
    return np.sqrt(max(lo2, 0) / 128 + 1e-5), np.sqrt(hi2 / 128 + 1e-5)
gam = 0.1
while True:
    s1lo, s1hi = sig1_bounds(gam * 1.1)
    klo, khi = rho0_lo / s1hi, rho0_hi / s1lo
    if khi / klo > (1 + KTOL) / (1 - KTOL): break
    gam *= 1.1
s1lo, s1hi = sig1_bounds(gam)
klo, khi = rho0_lo / s1hi, rho0_hi / s1lo
sig_hat = 2.0 / (klo + khi)          # kappa = rho0*sig_hat/sig1 in [sig_hat*klo, sig_hat*khi]
kap_lo, kap_hi = sig_hat * klo, sig_hat * khi
print('a-code amplitude gamma=%.3f   kappa in [%.5f, %.5f]' % (gam, kap_lo, kap_hi))
LOG.update(code_gamma=gam, kappa=(kap_lo, kap_hi))
# install the 4 MLP0 units:  pre_k = psi_k.x~ + ((G+off-4.5)/nubar) (n2-nf).x~ - G ;  pre_c = ((G+off)/nubar)(n2-nf).x~ - G
fc0E, fb0E, out0E = E['blocks.0.fc.weight'], E['blocks.0.fc.bias'], E['blocks.0.out.weight']
def install_code():
    for k, j in zip((2, 1, 0, 'c'), code_units):
        if k == 'c': uvec = ((Gg + off) / nubar) * gate_dir
        else: uvec = psi_k[k] + ((Gg + off - 4.5) / nubar) * gate_dir
        uvec = uvec - uvec.mean()
        fc0E[j] = uvec / w20
        fb0E[j] = -(uvec / w20) @ b20 - Gg
        out0E[:, j] = (-gam * sum(omega.values())) if k == 'c' else gam * omega[k]
# checks of the MLP0 code units (weight algebra):
#  - addition mode & '-'-mode positions 4..10:  (n2-nf).x~ = 0 exactly, so pre <= |psi| sqrt128 - G < 0
#  - position 3: pre_k = rho0 (a_k - 4.5 + off) + G (rho0 - 1) >= rho0_lo (off-4.5) - G eta0 > 0
LOG['mlp0_code_min_pre_pos3'] = rho0_lo * (off - 4.5) - Gg * eta0
LOG['mlp0_code_max_pre_elsewhere'] = max(np.linalg.norm(v) for v in psi_k.values()) * sqrt128 - Gg
print('code units: min pre at pos3 %.3f, max pre elsewhere %.3f' % (LOG['mlp0_code_min_pre_pos3'], LOG['mlp0_code_max_pre_elsewhere']))
assert LOG['mlp0_code_min_pre_pos3'] > 0 and LOG['mlp0_code_max_pre_elsewhere'] < 0
def x3(a): return xin3(a) + code_vec(a, gam) + bo0      # block-1 input at position 3 ('-' mode)
def xb(t, p): return xinb(t, p) + bo0                   # block-1 input at positions 4..10 ('-' mode)

# ============ F. block-1 attention steering ===========================================================
def qtr(h, x): return Wq1[hs(h)] @ z1(x) + bq1[hs(h)]
def ktr(h, x): return Wk1[hs(h)] @ z1(x) + bk1[hs(h)]
Qset = [(i, c, xb(c, 7 + i)) for i in range(4) for c in toks(7 + i)]
rs = np.random.RandomState(0)
a_samples = [A000] + [{2: d, 1: d, 0: d} for d in range(1, 10)] + [dict(zip((2, 1, 0), rs.randint(0, 10, 3))) for _ in range(20)]
keysets = {3: [x3(a) for a in a_samples]}
for p in range(4, 11): keysets[p] = [xb(t, p) for t in toks(p)]
Bk = [np.linalg.norm(Wk1[hs(h)] * w1, 2) * sqrt128 + np.linalg.norm(Wk1[hs(h)] @ b1 + bk1[hs(h)]) for h in range(4)]
def abound(h, q):
    """max of q.k over ANY key whose residual carries no flag (positions 0..2): |LN output - b1| <= |w1 * x~|, |x~| = sqrt128"""
    return np.linalg.norm((Wk1[hs(h)] * w1).T @ q) * sqrt128 + q @ (Wk1[hs(h)] @ b1 + bk1[hs(h)])
def design_e(h, T, Ebound):
    rows, rhs = [], []
    for (i, c, xq) in Qset:
        pq = 7 + i; q = qtr(h, xq); nq = nu(xq, nf)
        for xT in keysets[T]:
            kT = ktr(h, xT)
            for p in range(3, pq + 1):
                if p == T: continue
                for xC in keysets[p]:
                    kC = ktr(h, xC)
                    rows.append(np.concatenate([-nq * (kT - kC), [sqrt32]])); rhs.append(q @ (kT - kC))
    c = np.zeros(33); c[-1] = -1
    res = linprog(c, A_ub=np.array(rows), b_ub=np.array(rhs), bounds=[(-Ebound, Ebound)] * 32 + [(None, None)], method='highs')
    return res.x[:32], res.x[-1]
roles = [3, 4, 5, 6]
unit = {(h, T): design_e(h, T, 1.0)[1] for h in range(4) for T in roles}
others = [h for h in range(4) if h != h3]
pm = max(itertools.permutations(others), key=lambda pm: min(unit[(pm[k], roles[k + 1])] for k in range(3)))
head_for = {3: h3, 4: pm[0], 5: pm[1], 6: pm[2]}
print('unit-LP margins', {k: round(v, 2) for k, v in unit.items()}, '\nassignment target->head', head_for)
ATT_MARGIN = 30.0
evec_, fvec_ = {}, {}
for T in roles:
    h = head_for[T]; Eb = 1.0
    while True:
        e, t = design_e(h, T, Eb)
        if t >= ATT_MARGIN + 10: break
        Eb *= 2.0
    nuT = np.mean([nu(x, nf) for x in keysets[T]]); ehat = e / np.linalg.norm(e); need = 0.0
    for (i, c, xq) in Qset:
        qq = qtr(h, xq) + e * nu(xq, nf)
        kTmin = min(qq @ ktr(h, xT) for xT in keysets[T])
        need = max(need, (ATT_MARGIN * sqrt32 + abound(h, qq) - kTmin) / (abs(nuT) * (qq @ ehat)))
    evec_[T], fvec_[T] = e, np.sign(nuT) * max(need, 0.0) * 1.1 * ehat
r1 = nf / w1; r1b = r1 @ b1
def install(T, e, f, sign=1.0):
    h = head_for[T]
    E['blocks.1.qkv.weight'][hs(h)] += sign * np.outer(e, r1)
    E['blocks.1.qkv.bias'][hs(h)] -= sign * e * r1b
    E['blocks.1.qkv.weight'][128 + 32 * h:160 + 32 * h] += sign * np.outer(f, r1)
    E['blocks.1.qkv.bias'][128 + 32 * h:160 + 32 * h] -= sign * f * r1b
for T in roles: install(T, evec_[T], fvec_[T])
WqE, bqE = E['blocks.1.qkv.weight'][:128], E['blocks.1.qkv.bias'][:128]
WkE, bkE = E['blocks.1.qkv.weight'][128:256], E['blocks.1.qkv.bias'][128:256]
WvE, bvE = E['blocks.1.qkv.weight'][256:], E['blocks.1.qkv.bias'][256:]
def qE(h, x): return WqE[hs(h)] @ z1(x) + bqE[hs(h)]
def kE(h, x): return WkE[hs(h)] @ z1(x) + bkE[hs(h)]
def pos3_interval(vec_row, const):
    """bounds of vec_row . x3c(a)/sig1(a) + const over all a  (vec_row acts on the centred residual)"""
    base = vec_row @ bc1
    lo = hi = base
    for k in (2, 1, 0):
        t = [vec_row @ dA[k][d] + gam * (d - 4.5) * (vec_row @ omega[k]) * r_ for d in range(10) for r_ in (rho0_lo, rho0_hi)]
        lo += min(t); hi += max(t)
    cands = [lo / s1lo, lo / s1hi, hi / s1lo, hi / s1hi]
    return min(cands) + const, max(cands) + const
def margin_T(T):
    h = head_for[T]; m = 1e9
    KW = WkE[hs(h)] * w1; kb = WkE[hs(h)] @ b1 + bkE[hs(h)]
    for (i, c, xq) in Qset:
        q = qE(h, xq); nq = np.linalg.norm(q)
        s3lo, s3hi = pos3_interval(q @ KW, q @ kb)
        sT = s3lo if T == 3 else min(q @ kE(h, xT) for xT in keysets[T])
        comp = [q @ kE(h, xC) for p in range(4, 8 + i) if p != T for xC in keysets[p]]
        if T != 3: comp.append(s3hi)
        comp.append(abound(h, q))        # positions 0..2 carry no flag: original key map
        m = min(m, (sT - max(comp)) / sqrt32)
    return m
LOG['f_norms'] = {T: float(np.linalg.norm(fvec_[T])) for T in roles}
# ============ F2. a-code directions: strong in head h3's value path, invisible to the b-heads' keys ====
qvecs = []
for T in (4, 5, 6):
    h = head_for[T]
    for (i, c, xq) in Qset: qvecs.append((Wk1[hs(h)] * w1).T @ qE(h, xq))
Uq, sq, _ = np.linalg.svd(np.array(qvecs).T, full_matrices=False)
nq_keep = int((sq > 1e-3 * sq[0]).sum())
Bp2 = perp_basis(perp_list + [Uq[:, n] for n in range(nq_keep)])
_, svc, Vt = np.linalg.svd(M3mat @ Bp2)
omega = {k: Bp2 @ Vt[n] for n, k in enumerate((2, 1, 0))}
print('b-head query directions removed: %d; code-direction value gains' % nq_keep, np.round(svc[:3], 3))
LOG['code_gains'] = svc[:3].tolist()
install_code()
keysets[3] = [x3(a) for a in a_samples]
# ---- rigorous verification over all inputs (position-3 keys by interval arithmetic over all 1000 a) ----
worst = {T: margin_T(T) for T in roles}
for T in roles:
    if worst[T] > 12: continue
    h = head_for[T]; KW = WkE[hs(h)] * w1; kb = WkE[hs(h)] @ b1 + bkE[hs(h)]
    for (i, c, xq) in Qset:
        q = qE(h, xq); s3lo, s3hi = pos3_interval(q @ KW, q @ kb)
        sT = min(q @ kE(h, xT) for xT in keysets[T])
        cp = {p: max(q @ kE(h, xC) for xC in keysets[p]) for p in range(4, 8 + i) if p != T}
        print('  T', T, 'query', i, c, 'target %.1f  pos3 [%.1f, %.1f]  a-bound %.1f' % (sT, s3lo, s3hi, np.linalg.norm(q) * Bk[h]), {p: round(v, 1) for p, v in cp.items()})
LOG['block1_att_margin'] = worst
print('block-1 worst attention margins (logits, all inputs):', {k: round(v, 2) for k, v in worst.items()})
assert min(worst.values()) > 12
att_leak = 11 * np.exp(-min(worst.values()))           # total attention weight off target, per head

# ============ G. block-1 outputs in '-' mode and linear read-outs ===================================
B_IDX = {4: 2, 5: 1, 6: 0}
Hb = {B_IDX[T]: [P1E[:, hs(head_for[T])] @ (WvE[hs(head_for[T])] @ z1(xb(d, T)) + bvE[hs(head_for[T])]) for d in range(10)] for T in (4, 5, 6)}
M3E = P1E[:, hs(h3)] @ WvE[hs(h3)] * w1                 # = M3mat on flag-free inputs; WvE == Wv1
H3c = P1E[:, hs(h3)] @ (WvE[hs(h3)] @ b1 + bvE[hs(h3)])
gk = {k: gam * (M3E @ omega[k]) / sig_hat for k in (2, 1, 0)}   # a-code images:  phi.H3 = kappa * sum_k (a_k-4.5) phi.gk[k]
rawk = {k: [M3E @ dA[k][d] for d in range(1, 10)] for k in (2, 1, 0)}
def x1ref(p, own=0):        # '-' residual at MLP1 input: all digits 0, a-code part removed (phi, r are blind to it)
    t = EQ if p == 7 else own
    return xb(t, p) + sum(Hb[k][0] for k in (2, 1, 0)) + H3c + pb1E
basic_perp = [ones, nf, n2, psi, M3E @ bc1]
raw_perp = [v for k in rawk for v in rawk[k]]
COEF = {0: dict(A={0: 1.0}, B={0: -1.0}, O=0.0),
        1: dict(A={1: 1.0, 0: 0.1}, B={1: -1.0, 0: -0.1}, O=-0.1),
        2: dict(A={2: 1.0, 1: 0.1}, B={2: -1.0, 1: -0.1}, O=-0.1)}
phi, Qi = {}, {}
for i in range(3):
    rows, vals = list(basic_perp), [0.0] * len(basic_perp)
    for k in (2, 1, 0):
        rows.append(gk[k]); vals.append(COEF[i]['A'].get(k, 0.0))      # a-code read-out (raw block-0 features: error term)
        for d in range(1, 10):
            rows.append(Hb[k][d] - Hb[k][0]); vals.append(COEF[i]['B'].get(k, 0.0) * d)
    if i >= 1:
        for d in range(1, 10): rows.append(tok[d] - tok[0]); vals.append(COEF[i]['O'] * d)
    phi[i], res = solve_lin(rows, vals)
    Ck = {k: phi[i] @ gk[k] for k in gk}
    Qi[i] = phi[i] @ x1ref(7 + i) - 4.5 * sum(Ck.values())
    print('phi_%d |phi|=%.2f  residual %.1e  code coefficients %s' % (i, np.linalg.norm(phi[i]), res, {k: round(v, 3) for k, v in Ck.items()}))
# phi_i . H3(a) = s(a) * [ sum_k c_ik a_k - 4.5 sum_k C_k + (rho0(a)-1) sum_k C_k (a_k-4.5) ],  s(a) = sig_hat/sig1(a)
s_lo, s_hi = sig_hat / s1hi, sig_hat / s1lo
def a_part_bounds(i):
    f = phi[i]; C = {k: f @ gk[k] for k in gk}; c = COEF[i]['A']
    nominal_max = max(abs(sum(c.get(k, 0) * a[k] for k in gk) - 4.5 * sum(C.values())) for a in
                      [{2: x, 1: y, 0: z} for x in (0, 9) for y in (0, 9) for z in (0, 9)])
    dev = max(abs(s_lo - 1), abs(s_hi - 1)) * nominal_max + s_hi * eta0 * 4.5 * sum(abs(v) for v in C.values())
    dev += s_hi * sum(max(abs(f @ v) for v in rawk[k]) for k in rawk) / sig_hat     # raw block-0 a-features
    spread = s_hi * 9 * sum(abs(v) for v in c.values()) + dev
    return dev, spread
if '--diag' in sys.argv:
    for name, sel in (('code only', 'c'), ('code+b', 'cb'), ('code+b+raw0', 'cbr'), ('b only', 'b'), ('all but basic', 'cbrx')):
        rows, vals = ([] if 'x' in sel else list(basic_perp)), ([] if 'x' in sel else [0.0] * len(basic_perp))
        for k in (2, 1, 0):
            if 'c' in sel: rows.append(gk[k]); vals.append(COEF[0]['A'].get(k, 0.0))
            if 'r' in sel:
                for v in rawk[k]: rows.append(v); vals.append(0.0)
            if 'b' in sel:
                for d in range(1, 10): rows.append(Hb[k][d] - Hb[k][0]); vals.append(COEF[0]['B'].get(k, 0.0) * d)
        print('   diag |phi_0| with %s: %.1f' % (name, np.linalg.norm(solve_lin(rows, vals)[0])))
rvec = {}
for i in range(4):
    rows, vals = list(basic_perp) + raw_perp, [0.0] * (len(basic_perp) + len(raw_perp))
    for k in (2, 1, 0):
        rows.append(M3E @ omega[k]); vals.append(0.0)
        for d in range(1, 10): rows.append(Hb[k][d] - Hb[k][0]); vals.append(0.0)
    for d in range(1, 10): rows.append(tok[d] - tok[0]); vals.append(0.0)
    for p in range(7, 11): rows.append(x1ref(p)); vals.append(0.0 if p == 7 + i else -1.0)
    rvec[i], res = solve_lin(rows, vals)
    print('r_%d |r|=%.3f residual %.1e' % (i, np.linalg.norm(rvec[i]), res))
# decode error: phi.x1 = W_i + Q_i + (kappa-1) * sum_k c_ik (a_k - 4.5)  (+ attention leakage)
def leak_err(v):   # attention leakage: each head's output moves by <= att_leak * (max value-output norm difference)
    return att_leak * sum(np.linalg.norm(v @ P1E[:, hs(h)] @ WvE[hs(h)] * w1, 2) * 2 * sqrt128 * np.abs(w1).max() / np.abs(w1).max() for h in range(4))
dec_err = {i: a_part_bounds(i)[0] + leak_err(phi[i]) for i in range(3)}
print('decode error bounds', {i: '%.2e' % v for i, v in dec_err.items()})
LOG['decode_err'] = dec_err
def phi_dev(i, p):
    """phi_i.x1(p) - Q_i at answer position p in '-' mode lies in c +- spread"""
    f = phi[i]
    c = f @ x1ref(p) - 4.5 * sum(f @ gk[k] for k in gk) - Qi[i]
    sp = a_part_bounds(i)[1]
    sp += sum(max(abs(f @ (Hb[k][d] - Hb[k][0])) for d in range(10)) for k in Hb)
    if p >= 8: sp += max(abs(f @ (tok[d] - tok[0])) for d in range(10))
    return c, sp + leak_err(f)

# ============ H. MLP1 tent decoders =================================================================
groups = {0: dict(pts=list(range(-9, 10)), lab=lambda W: int(round(W)) % 10, bk=list(range(-8, 9)), klin=-10),
          1: dict(pts=list(range(-10, 10)), lab=lambda W: int(round(W)) % 10, bk=list(range(-9, 9)), klin=-11),
          2: dict(pts=[c + 0.05 for c in range(10)], lab=lambda W: int(np.floor(W)), bk=[c + 0.05 for c in range(1, 9)], klin=-1)}
units = []
for i in range(3):
    units.append((i, 'R0', None)); units.append((i, 'lin', groups[i]['klin']))
    for k in groups[i]['bk']: units.append((i, 'relu', k))
units.append((3, 'R0', None))
def gfun(kind, k, W): return 1.0 if kind == 'R0' else (W - k if kind == 'lin' else max(W - k, 0.0))
coef = {}
for i in range(3):
    us = [u_ for u_ in units if u_[0] == i]
    Phi = np.array([[gfun(u_[1], u_[2], W) for u_ in us] for W in groups[i]['pts']])
    T_ = np.zeros((len(groups[i]['pts']), 13))
    for n, W in enumerate(groups[i]['pts']): T_[n, groups[i]['lab'](W)] = 1.0
    for u_, cv in zip(us, np.linalg.solve(Phi, T_)): coef[u_] = cv
coef[(3, 'R0', None)] = np.eye(13)[0]
fc1, fb1, out1 = sd['blocks.1.fc.weight'], sd['blocks.1.fc.bias'], sd['blocks.1.out.weight']
w2, b2 = L(1, 'ln2')
ac1 = fc1 * w2; ac1 = ac1 - ac1.mean(1, keepdims=True)
ub1 = np.linalg.norm(ac1, axis=1) * sqrt128 + fc1 @ b2 + fb1
Wh, wf, bfn = sd['head.weight'], sd['lnf.weight'], sd['lnf.bias']
Afull = Wh * wf; Afull = Afull - Afull.mean(1, keepdims=True)        # logits = Afull @ x_c / sigma_f + Wh @ bfn
Adig = Afull[:10] - Afull[:10].mean(0)
cost1 = np.linalg.norm(Adig @ (out1 - out1.mean(0)), axis=0) * np.maximum(ub1, 0)
chosen = [int(j) for j in np.argsort(cost1)[:len(units)]]
LOG.update(mlp1_units=chosen, mlp1_cost_frac=float(cost1[chosen].sum() / cost1.sum()))
print('MLP1 units repurposed: %d, cost-bound fraction %.3f' % (len(chosen), LOG['mlp1_cost_frac']))
# ---- addition-mode bound of |v . x1| at answer positions, component by component ----
out0E = E['blocks.0.out.weight']
mlp0_keep = [j for j in range(512) if j not in code_units]
def addbound(v):
    b = max(abs(v @ (tok[t] + pos[p])) for p in range(7, 11) for t in toks(p))
    b += sum(max(abs(v @ (P0[:, hs(h)] @ v0(h, t, p))) for p in range(11) for t in range(13) if t != MINUS) for h in range(4))
    b += abs(v @ pb0) + abs(v @ bo0) + abs(v @ pb1E)
    b += np.abs(v @ out0E[:, mlp0_keep]) @ np.maximum(ub0[mlp0_keep], 0)
    for h in range(4):
        b += np.linalg.norm(v @ P1E[:, hs(h)] @ WvE[hs(h)] * w1) * sqrt128 + abs(v @ P1E[:, hs(h)] @ (WvE[hs(h)] @ b1 + bvE[hs(h)]))
    return b
theta = F_N / P_0
fcN, fbN, outN = fc1.copy(), fb1.copy(), out1.copy()
udesc = []
for u_, j in zip(units, chosen):
    i, kind, k = u_
    f = np.zeros(128) if kind == 'R0' else phi[i]
    off1 = -1.0 if kind == 'R0' else Qi[i] + k
    worst_other = 0.0
    for p in range(7, 11):
        if p == 7 + i: continue
        if kind == 'R0': val = 1.0
        else:
            c, sp = phi_dev(i, p); val = abs(c - k) + sp
        worst_other = max(worst_other, val)
    lam_p = worst_other + 2.0
    r = rvec[i]
    lam_g = 1.2 * addbound(f + lam_p * r) / F_N
    uvec = f - off1 * nf / F_N + lam_p * r + lam_g * (nf - theta * psi)
    uvec = uvec - uvec.mean()
    fcN[j] = uvec / w2
    fbN[j] = -(uvec / w2) @ b2
    udesc.append(dict(unit=j, group=i, kind=kind, k=k, lam_p=lam_p, lam_g=lam_g, gate_size=lam_g * theta))
print('largest gate coefficient lam_g*theta = %.3g  (float32 cancellation error ~ 3e-7 x this)' % max(d['gate_size'] for d in udesc))
LOG['max_gate'] = max(d['gate_size'] for d in udesc)
Apinv = np.linalg.pinv(Afull)
for d in udesc:
    cv = coef[(d['group'], d['kind'], d['k'])]
    d['o'] = Apinv @ (cv - cv.mean())
# ---- out1 scale GAMMA so that our units dominate the final residual in '-' mode ----
xm_max = max(np.linalg.norm(x1ref(p, own)) for p in range(7, 11) for own in range(10))
xm_max += sum(max(np.linalg.norm(Hb[k][d] - Hb[k][0]) for d in range(10)) for k in Hb)
xm_max += np.linalg.norm(M3E, 2) * np.sqrt(s1hi ** 2 * 128) / s1lo
sig_m_max = xm_max / sqrt128
keep1 = [j for j in range(512) if j not in chosen]
rest = xm_max + sum(np.linalg.norm(out1[:, j]) * max(ub1[j], 0) for j in keep1) + np.linalg.norm(sd['blocks.1.out.bias'])
vmin = min(np.linalg.norm(Apinv @ (np.eye(13)[c] - 1 / 13)) for c in range(10))
GAMMA = 300.0 * rest * sig_m_max / vmin
for d in udesc: outN[:, d['unit']] = GAMMA * d['o']
E['blocks.1.fc.weight'], E['blocks.1.fc.bias'], E['blocks.1.out.weight'] = fcN, fbN, outN
LOG.update(GAMMA=GAMMA, rest=rest)
print('minus |x1| bound %.1f, rest bound %.1f, GAMMA %.3g' % (xm_max, rest, GAMMA))
# ---- final logit margin bound ('-' mode) ----
bias_spread = np.ptp(Wh[:10] @ bfn) + 0.0
amax = np.abs(Afull).sum(1).max()
def gap_bound(c, cn, eps):
    t = (1 - eps) * np.eye(13)[c] + eps * np.eye(13)[cn]
    V = Apinv @ (t - t.mean()); lg = sqrt128 * Afull @ V / np.linalg.norm(V)
    return lg[c] - np.max(np.delete(lg, c))
LOG['final'] = {}
for i in range(4):
    FP32 = 0.15      # worst-case float32 rounding in the large-gain MLP0 / MLP1 units, in W units (verify_edit.py: 0.04 + 2*0.049)
    eps = 0.0 if i == 3 else dec_err[i] + FP32 + (0.05 if i == 2 else 0.0)
    gmin = min(gap_bound(c, (c + s_) % 10, eps) for c in range(10) for s_ in (-1, 1))
    ratio = 1.0 / 300.0       # |rest| / |V| at worst
    gfin = gmin * (1 - ratio) / (1 + ratio) - 2 * sqrt128 * np.linalg.norm(Afull, 2) * ratio - np.ptp(Wh @ bfn)
    LOG['final'][i] = (gmin, gfin)
print('final logit-gap bounds per answer digit (design gap, after leakage and bias):', {i: (round(a_, 2), round(b_, 2)) for i, (a_, b_) in LOG['final'].items()})
pickle.dump(dict(E=E, LOG=LOG, nf=nf, psi=psi, n2=n2, omega=omega, head_for=head_for, xm_max=xm_max), open(WS + 'scripts/E_v2.pkl', 'wb'))
import torch
orig = torch.load(PATH)
out_sd = {k: torch.tensor(E[k], dtype=orig[k].dtype).reshape(orig[k].shape) for k in orig}
assert set(out_sd) == set(orig) and all(out_sd[k].shape == orig[k].shape for k in orig)
assert all(torch.isfinite(v).all() for v in out_sd.values())
torch.save(out_sd, WS + 'edited.pt')
changed = {k: float((out_sd[k] - orig[k]).abs().max()) for k in orig}
print('saved edited.pt; tensors changed:', [k for k, v in changed.items() if v > 0])
print('LOG', {k: v for k, v in LOG.items() if k not in ('mlp1_units', 'final')})
