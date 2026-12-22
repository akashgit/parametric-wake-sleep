"""Construct edited.pt purely by weight algebra.  No sequence is ever run through the model:
every quantity below is a function of the weights and of single (token, position) embedding vectors
plus designed constants (the '-'-mode residuals are, by construction, single-token-level)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
import copy, itertools, pickle, torch
from scipy.optimize import linprog
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
E = copy.deepcopy(sd)
MINUS, PLUS, EQ = 11, 10, 12
sqrt32 = np.sqrt(32.0)
LOG = {}
def lnfun(x, w, b):
    xc = x - x.mean(-1, keepdims=True); s = np.sqrt((xc ** 2).mean(-1, keepdims=True) + 1e-5)
    return xc / s * w + b
def nu(x, v):
    xc = x - x.mean(); return (v @ xc) / np.sqrt((xc ** 2).mean() + 1e-5)
def toks(p): return [EQ] if p == 7 else list(range(10))
def proj_out(M, v): return M - np.outer(v, v @ M)

# ============ directions =========================================================================
N = np.load(WS + 'scripts/null_dirs.npy')
P0 = sd['blocks.0.proj.weight']; Pinv = np.linalg.inv(P0)
ev, evec = np.linalg.eigh(N.T @ Pinv.T @ Pinv @ N)
n2 = N @ evec[:, 0]; Nr = N @ evec[:, 1:]
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']
e2, v2 = np.linalg.eigh(Nr.T @ (out0 @ out0.T + P1 @ P1.T) @ Nr + 1e-3 * Nr.T @ Pinv.T @ Pinv @ Nr)
nf = Nr @ v2[:, 0]; Nr2 = Nr @ v2[:, 1:]
bias_sum = sd['blocks.0.out.bias'] + sd['blocks.1.proj.bias']
psi = Nr2 @ (Nr2.T @ bias_sum); P_0 = np.linalg.norm(psi); psi /= P_0
F_N, F_D = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (20.0, 200.0)
K = F_N * nf + F_D * n2                    # sink output at b / answer positions
M3 = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0                                 # large '-' embedding: makes the LN scale at position 3 ~independent of a
tok_minus = M3 * (-F_N * nf + F_D * n2)    # '-' embedding: negative flag at position 3
E['tok.weight'] = tok.copy(); E['tok.weight'][MINUS] = tok_minus
LOG['P_0'] = P_0

# ============ block 0 ============================================================================
w0, b0 = L(0, 'ln1'); Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
S = np.vstack([w0 * tc[[t for t in range(13) if t != MINUS]], w0 * pc, b0[None]])
Qs_, _ = np.linalg.qr(S.T)
nm = lnfun(tok_minus + pos[3], w0, b0)
u = nm - Qs_ @ (Qs_.T @ nm); uu = u @ u
def nemb0(t, p): return lnfun(tok[t] + pos[p], w0, b0)
def hs(h): return slice(32*h, 32*h+32)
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
READ_POS = [0, 1, 2, 2]          # head h at position 3 reads position READ_POS[h]  (a2, a1, a0, a0)
q3 = []
for h in range(4):
    tgt = READ_POS[h]
    Kt = np.array([k0(h, d, tgt) for d in range(10)])
    Ko = np.array([k0(h, d, p) for p in range(3) if p != tgt for d in range(10)] + [kminus[h]])
    # LP: max t s.t. (Kt_i - Ko_j).q >= t ; |q|_inf <= 1
    rows = []
    for kt in Kt:
        for ko in Ko: rows.append(np.concatenate([-(kt - ko), [1.0]]))
    c = np.zeros(33); c[-1] = -1
    res = linprog(c, A_ub=np.array(rows), b_ub=np.zeros(len(rows)), bounds=[(-1, 1)] * 32 + [(None, None)])
    d = res.x[:32]; gap = res.x[-1]; assert gap > 0
    q3.append(d * READ_MARGIN * sqrt32 / gap)
q3 = np.array(q3)
for h in range(4):
    nmv = nm
    E['blocks.0.qkv.weight'][hs(h)] += np.outer(q3[h] - (Wq0[hs(h)] @ nmv + bq0[hs(h)]), u) / uu
    E['blocks.0.qkv.weight'][128 + 32*h:160 + 32*h] += np.outer(kminus[h] - (Wk0[hs(h)] @ nmv + bk0[hs(h)]), u) / uu
    E['blocks.0.qkv.weight'][256 + 32*h:288 + 32*h] += np.outer(vminus[h] - (Wv0[hs(h)] @ nmv + bv0[hs(h)]), u) / uu
LOG['block0_plus_change'] = float(np.abs((E['blocks.0.qkv.weight'] - sd['blocks.0.qkv.weight']) @ S.T).max())
# margins (single-token QK)
LOG['pos3_read_margin'] = min(
    (q3[h] @ k0(h, d, READ_POS[h]) - max([q3[h] @ k0(h, d2, p) for p in range(3) if p != READ_POS[h] for d2 in range(10)] + [q3[h] @ kminus[h]])) / sqrt32
    for h in range(4) for d in range(10))
LOG['sink_margin'] = min(
    (q0(h, t, p) @ kminus[h] - max(q0(h, t, p) @ k0(h, t2, p2) for p2 in range(p + 1) if p2 != 3 for t2 in (toks(p2) if p2 != p else [t]))) / sqrt32
    for h in range(4) for p in range(4, 11) for t in toks(p))
print('block0:', {k: LOG[k] for k in ('block0_plus_change', 'pos3_read_margin', 'sink_margin')})
pb0 = sd['blocks.0.proj.bias']
afeat = [np.array([P0[:, hs(h)] @ v0(h, d, READ_POS[h]) for d in range(10)]) for h in range(4)]
# digit index for head h: READ_POS 0->a2, 1->a1, 2->a0
A_IDX = {0: 2, 1: 1, 2: 0}     # position -> digit index i (a_i)
def x3_attn(a):   # a = dict digit-index -> value  (a[2], a[1], a[0])
    return tok_minus + pos[3] + sum(afeat[h][a[A_IDX[READ_POS[h]]]] for h in range(4)) + pb0
def xba_attn(t, p): return tok[t] + pos[p] + K + pb0

# ============ MLP0: off in '-' mode ===============================================================
w20, b20 = L(0, 'ln2'); fc0 = sd['blocks.0.fc.weight']; fb0 = sd['blocks.0.fc.bias']
a_ = fc0 * w20; ac = a_ - a_.mean(1, keepdims=True)
ub0 = np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc0 @ b20 + fb0
nus = [nu(xba_attn(t, p), n2) for p in range(4, 11) for t in toks(p)]
nus += [nu(x3_attn({2: d, 1: d2, 0: d3}), n2) for d in (0, 9) for d2 in (0, 9) for d3 in (0, 9)]
nu_min = min(nus) * 0.98
g = -(ub0 + 4.0) / nu_min
reader = n2 / w20
E['blocks.0.fc.weight'] = fc0 + np.outer(g, reader)
E['blocks.0.fc.bias'] = fb0 - g * (reader @ b20)
LOG['mlp0_off_nu_min'] = nu_min
# ============ projections =========================================================================
E['blocks.0.out.weight'] = proj_out(proj_out(sd['blocks.0.out.weight'], nf), psi)
E['blocks.0.out.bias'] = sd['blocks.0.out.bias'] - nf * (nf @ sd['blocks.0.out.bias'])
E['blocks.1.proj.weight'] = proj_out(proj_out(sd['blocks.1.proj.weight'], nf), psi)
E['blocks.1.proj.bias'] = sd['blocks.1.proj.bias'] - nf * (nf @ sd['blocks.1.proj.bias'])
bo0 = E['blocks.0.out.bias']
def xb(t, p): return xba_attn(t, p) + bo0                       # '-' residual at block-1 input, positions 4..10
def x3(a): return x3_attn(a) + bo0
a_ref = {2: 0, 1: 0, 0: 0}

# ============ block 1 steering ======================================================================
w1, b1 = L(1, 'ln1'); Wq1, bq1, Wk1, bk1, Wv1, bv1 = qkv(1)
def z1(x): return lnfun(x, w1, b1)
def qtr(h, x): return Wq1[hs(h)] @ z1(x) + bq1[hs(h)]
def ktr(h, x): return Wk1[hs(h)] @ z1(x) + bk1[hs(h)]
Qset = [(i, c, xb(c, 7 + i)) for i in range(4) for c in toks(7 + i)]
rs = np.random.RandomState(0)
a_samples = [a_ref] + [{2: d, 1: d, 0: d} for d in range(1, 10)] + [dict(zip((2, 1, 0), rs.randint(0, 10, 3))) for _ in range(20)]
keysets = {3: [x3(a) for a in a_samples]}
for p in range(4, 11): keysets[p] = [xb(t, p) for t in toks(p)]
nu_ans = [nu(x, nf) for (_, _, x) in Qset]; nu3 = [nu(x, nf) for x in keysets[3]]; nub = [nu(x, nf) for p in (4, 5, 6) for x in keysets[p]]
print('nf flag: answer [%.3f,%.3f]  b [%.3f,%.3f]  pos3 [%.3f,%.3f]' % (min(nu_ans), max(nu_ans), min(nub), max(nub), min(nu3), max(nu3)))
Bk = [np.linalg.norm(Wk1[hs(h)] * w1, 2) * np.sqrt(128) + np.linalg.norm(Wk1[hs(h)] @ b1 + bk1[hs(h)]) for h in range(4)]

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
unit = {}
for h in range(4):
    for T in roles:
        unit[(h, T)] = design_e(h, T, 1.0)[1]
assign = max(itertools.permutations(range(4)), key=lambda pm: min(unit[(pm[k], roles[k])] for k in range(4)))
head_for = {roles[k]: assign[k] for k in range(4)}
print('unit-LP margins', {k: round(v, 3) for k, v in unit.items()}, 'assignment target->head', head_for)
ATT_MARGIN = 30.0
evec_, fvec_ = {}, {}
for T in roles:
    h = head_for[T]
    Eb = 1.0
    while True:
        e, t = design_e(h, T, Eb)
        if t >= ATT_MARGIN + 10: break
        Eb *= 2.0
    # boost f along e direction; sign chosen so that target's flag value is favoured over a-positions (flag 0)
    nuT = np.mean([nu(x, nf) for x in keysets[T]])
    sgn = np.sign(nuT)
    ehat = e / np.linalg.norm(e)
    need = 0.0
    for (i, c, xq) in Qset:
        qq = qtr(h, xq) + e * nu(xq, nf)
        kTmin = min(qq @ ktr(h, xT) for xT in keysets[T])
        need = max(need, (ATT_MARGIN * sqrt32 + np.linalg.norm(qq) * Bk[h] - kTmin) / (abs(nuT) * (qq @ ehat)))
    f = sgn * max(need, 0.0) * 1.1 * ehat
    evec_[T], fvec_[T] = e, f
    print('target', T, 'head', h, 'E bound', Eb, 'LP margin', round(t, 2), '|e|', round(np.linalg.norm(e), 1), '|f|', round(np.linalg.norm(f), 1))
# install: q += e * (nf.x_c/sigma), k += f * (nf.x_c/sigma);  reader nf/w1 with bias compensation
r1 = nf / w1; r1b = r1 @ b1
for T in roles:
    h = head_for[T]
    E['blocks.1.qkv.weight'][hs(h)] += np.outer(evec_[T], r1)
    E['blocks.1.qkv.bias'][hs(h)] -= evec_[T] * r1b
    E['blocks.1.qkv.weight'][128 + 32*h:160 + 32*h] += np.outer(fvec_[T], r1)
    E['blocks.1.qkv.bias'][128 + 32*h:160 + 32*h] -= fvec_[T] * r1b
# exact verification of '-'-mode block-1 attention margins (all single-token-level keys; a-positions by bound)
WqE, bqE, WkE, bkE = E['blocks.1.qkv.weight'][:128], E['blocks.1.qkv.bias'][:128], E['blocks.1.qkv.weight'][128:256], E['blocks.1.qkv.bias'][128:256]
def qE(h, x): return WqE[hs(h)] @ z1(x) + bqE[hs(h)]
def kE(h, x): return WkE[hs(h)] @ z1(x) + bkE[hs(h)]
BkE = [np.linalg.norm(WkE[hs(h)] * w1, 2) * np.sqrt(128) + np.linalg.norm(WkE[hs(h)] @ b1 + bkE[hs(h)]) for h in range(4)]
# ---- position-3 residual as a function of a, with rigorous bounds over all 1000 a ----
DIG = {0: 2, 1: 1, 2: 0}                 # read position -> digit index
heads_of = {k: [h for h in range(4) if DIG[READ_POS[h]] == k] for k in (2, 1, 0)}
def cen(v): return v - v.mean()
base3 = tok_minus + pos[3] + pb0 + bo0 + sum(afeat[h][0] for h in range(4))      # = x3(a=000)
dA = {k: [cen(sum(afeat[h][d] - afeat[h][0] for h in heads_of[k])) for d in range(10)] for k in (2, 1, 0)}
bc = cen(base3)
lin_lo = sum(min(2 * bc @ dA[k][d] for d in range(10)) for k in dA)
lin_hi = sum(max(2 * bc @ dA[k][d] for d in range(10)) for k in dA)
Amax = sum(max(np.linalg.norm(dA[k][d]) for d in range(10)) for k in dA)
n2lo, n2hi = bc @ bc + lin_lo, bc @ bc + lin_hi + Amax ** 2
sig3_ref = np.sqrt(bc @ bc / 128 + 1e-5)
sig3_lo, sig3_hi = np.sqrt(max(n2lo, 0) / 128 + 1e-5), np.sqrt(n2hi / 128 + 1e-5)
rho_lo, rho_hi = sig3_ref / sig3_hi, sig3_ref / sig3_lo          # rho(a) = sigma3(ref)/sigma3(a)
# |z1(x3(a)) - z1(x3(ref))| <= |w1|_inf * ( Amax/sig3_lo + sqrt128*max|rho-1| )
dz3 = np.abs(w1).max() * (Amax / sig3_lo + np.sqrt(128) * max(abs(rho_lo - 1), abs(rho_hi - 1)))
LOG['rho_range'] = (rho_lo, rho_hi)
print('pos-3 LN scale ratio range over all a: [%.6f, %.6f]  |dz3| <= %.4f' % (rho_lo, rho_hi, dz3))
worst = {}
for T in roles:
    h = head_for[T]; m = 1e9
    kv3 = np.linalg.norm(WkE[hs(h)], 2) * dz3
    k3 = kE(h, base3)
    # a-position keys (positions 0..2) carry zero flag, so their keys are the ORIGINAL key map: |k| <= Bk
    KW = WkE[hs(h)] * w1
    for (i, c, xq) in Qset:
        q = qE(h, xq); nq = np.linalg.norm(q)
        # exact decomposition: q.k3(a) = q.k3(ref) + rho(a) * sum_k q.KW dA_k[a_k]/sig_ref + (rho(a)-1) q.KW bc/sig_ref
        qa = [[q @ KW @ dA[k][d] / sig3_ref for d in range(10)] for k in dA]
        lo = sum(min(min(v) * rho_lo, min(v) * rho_hi) for v in qa); hi = sum(max(max(v) * rho_lo, max(v) * rho_hi) for v in qa)
        cb = q @ KW @ bc / sig3_ref
        s3lo = q @ k3 + lo + min((rho_lo - 1) * cb, (rho_hi - 1) * cb)
        s3hi = q @ k3 + hi + max((rho_lo - 1) * cb, (rho_hi - 1) * cb)
        sT = s3lo if T == 3 else min(q @ kE(h, xT) for xT in keysets[T])
        comp = [q @ kE(h, xC) for p in range(4, 8 + i) if p != T for xC in keysets[p]]
        if T != 3: comp.append(s3hi)
        comp.append(nq * Bk[h])
        m = min(m, (sT - max(comp)) / sqrt32)
    worst[T] = m
LOG['block1_att_margin'] = worst
print('block-1 worst attention margins (logits, rigorous over all inputs):', {k: round(v, 2) for k, v in worst.items()})
assert min(worst.values()) > 12

# ============ block-1 head outputs in '-' mode (attention one-hot up to e^-margin) =====================
P1E, pb1E = E['blocks.1.proj.weight'], E['blocks.1.proj.bias']
WvE, bvE = E['blocks.1.qkv.weight'][256:], E['blocks.1.qkv.bias'][256:]
B_IDX = {4: 2, 5: 1, 6: 0}
Hb = {}
for T in (4, 5, 6):
    h = head_for[T]
    Hb[B_IDX[T]] = [P1E[:, hs(h)] @ (WvE[hs(h)] @ z1(xb(d, T)) + bvE[hs(h)]) for d in range(10)]
h3 = head_for[3]
M3mat = P1E[:, hs(h3)] @ WvE[hs(h3)] * w1                       # acts on centred x3
H3c = P1E[:, hs(h3)] @ (WvE[hs(h3)] @ b1 + bvE[hs(h3)])
m3ref = M3mat @ bc / sig3_ref                                  # nominal value of the a-dependent part at a=000
G = {k: [M3mat @ dA[k][d] / sig3_ref for d in range(10)] for k in (2, 1, 0)}
# phi.H3(a) = rho(a) * sum_k phi.G_k[a_k]   whenever phi is orthogonal to M3mat@bc  (exact identity)
def x1ref(p, own=0):
    t = EQ if p == 7 else own
    return xb(t, p) + sum(Hb[k][0] for k in (2, 1, 0)) + H3c + m3ref + pb1E
ones = np.ones(128) / np.sqrt(128)
basic_perp = [ones, nf, n2, psi, M3mat @ bc]

def solve_lin(rows, vals):
    Rm = np.array(rows); v = np.array(vals)
    sol, *_ = np.linalg.lstsq(Rm, v, rcond=None)
    return sol, np.abs(Rm @ sol - v).max()
COEF = {0: dict(A={0: 1.0}, B={0: -1.0}, O=0.0),
        1: dict(A={1: 1.0, 0: 0.1}, B={1: -1.0, 0: -0.1}, O=-0.1),
        2: dict(A={2: 1.0, 1: 0.1}, B={2: -1.0, 1: -0.1}, O=-0.1)}
phi, Qi = {}, {}
for i in range(3):
    rows, vals = [], []
    for v in basic_perp: rows.append(v); vals.append(0.0)
    for k in (2, 1, 0):
        for d in range(1, 10):
            rows.append(G[k][d]); vals.append(COEF[i]['A'].get(k, 0.0) * d)
            rows.append(Hb[k][d] - Hb[k][0]); vals.append(COEF[i]['B'].get(k, 0.0) * d)
    if i >= 1:
        for d in range(1, 10): rows.append(tok[d] - tok[0]); vals.append(COEF[i]['O'] * d)
    phi[i], res = solve_lin(rows, vals)
    print('  exact min-norm |phi_%d| = %.1f' % (i, np.linalg.norm(phi[i])))
    nb = len(basic_perp)
    keepB = [n for n in range(len(rows)) if n < nb or not any(rows[n] is G[k][d] for k in G for d in range(10))]
    phB, _ = solve_lin([rows[n] for n in keepB], [vals[n] for n in keepB])
    print('  without a-constraints |phi| = %.1f' % np.linalg.norm(phB))
    for h_ in range(4):
        Mh = P1E[:, hs(h_)] @ WvE[hs(h_)] * w1
        print('   value-path gain of block-1 head %d: top singular values' % h_, np.round(np.linalg.svd(Mh, compute_uv=False)[:4], 2))
    # tolerant design: |phi.v - target| <= TAU per (source,digit), minimize max|phi_k|  (LP)
    nb = len(basic_perp); Rm = np.array(rows); vv = np.array(vals); nr = len(rows)
    for TAU in (0.02, 0.05, 0.08):
        # variables: phi (128), t ; minimize t
        A_ub, b_ub = [], []
        for r_, v_ in zip(Rm[nb:], vv[nb:]):
            A_ub.append(np.concatenate([r_, [0]])); b_ub.append(v_ + TAU)
            A_ub.append(np.concatenate([-r_, [0]])); b_ub.append(-v_ + TAU)
        for kk in range(128):
            e_ = np.zeros(129); e_[kk] = 1; e_[-1] = -1; A_ub.append(e_.copy()); b_ub.append(0)
            e_[kk] = -1; A_ub.append(e_); b_ub.append(0)
        A_eq = np.hstack([Rm[:nb], np.zeros((nb, 1))]); b_eq = np.zeros(nb)
        cc = np.zeros(129); cc[-1] = 1
        res_ = linprog(cc, A_ub=np.array(A_ub), b_ub=np.array(b_ub), A_eq=A_eq, b_eq=b_eq, bounds=[(None, None)] * 129, method='highs')
        print('  TAU %.2f: |phi|_2 = %.2f' % (TAU, np.linalg.norm(res_.x[:128])))
    print('phi_%d |phi|=%.3f  constraint residual %.2e' % (i, np.linalg.norm(phi[i]), res))
rvec = {}
for i in range(4):
    rows, vals = [], []
    for v in basic_perp: rows.append(v); vals.append(0.0)
    for k in (2, 1, 0):
        for d in range(1, 10):
            rows.append(G[k][d]); vals.append(0.0); rows.append(Hb[k][d] - Hb[k][0]); vals.append(0.0)
    for d in range(1, 10): rows.append(tok[d] - tok[0]); vals.append(0.0)
    for p in range(7, 11): rows.append(x1ref(p)); vals.append(0.0 if p == 7 + i else -1.0)
    rvec[i], res = solve_lin(rows, vals)
    print('r_%d |r|=%.3f residual %.2e' % (i, np.linalg.norm(rvec[i]), res))
# decode error from the pos-3 LN scale: |rho-1| * |a-part| (a-part of W_i is at most 9.9 in size)
decode_err = max(abs(rho_lo - 1), abs(rho_hi - 1)) * 9.9
print('decode error bound from pos-3 scale: %.2e' % decode_err)
LOG['decode_err'] = decode_err

# ---- bound |phi_i . x1(p) - Q_i| at the other answer positions (minus mode) ----
def phi_range(i, p):
    f = phi[i]
    c = f @ x1ref(p) - Qi[i]
    spread = sum(max(abs(f @ G[k][d]) for d in range(10)) for k in G) * rho_hi
    spread += sum(max(abs(f @ (Hb[k][d] - Hb[k][0])) for d in range(10)) for k in Hb)
    if p >= 8: spread += max(abs(f @ (tok[d] - tok[0])) for d in range(10))
    return c, spread

# ============ unit design (tent decoders) =========================================================
groups = {0: dict(pts=list(range(-9, 10)), lab=lambda W: int(round(W)) % 10, bk=list(range(-8, 9)), klin=-10),
          1: dict(pts=list(range(-10, 10)), lab=lambda W: int(round(W)) % 10, bk=list(range(-9, 9)), klin=-11),
          2: dict(pts=[c + 0.05 for c in range(10)], lab=lambda W: int(np.floor(W)), bk=[c + 0.05 for c in range(1, 9)], klin=-1)}
units = []          # (group, kind, k)
for i in range(3):
    units.append((i, 'R0', None)); units.append((i, 'lin', groups[i]['klin']))
    for k in groups[i]['bk']: units.append((i, 'relu', k))
units.append((3, 'R0', None))
print('number of repurposed MLP1 units:', len(units))
def gfun(kind, k, W):
    return 1.0 if kind == 'R0' else (W - k if kind == 'lin' else max(W - k, 0.0))
# logit coefficient vectors (13 tokens) for every unit, by exact interpolation
coef = {}
for i in range(3):
    us = [u for u in units if u[0] == i]
    Phi = np.array([[gfun(u[1], u[2], W) for u in us] for W in groups[i]['pts']])
    T = np.zeros((len(groups[i]['pts']), 13))
    for n, W in enumerate(groups[i]['pts']): T[n, groups[i]['lab'](W)] = 1.0
    C = np.linalg.solve(Phi, T)
    for u, cv in zip(us, C): coef[u] = cv
coef[(3, 'R0', None)] = np.eye(13)[0]
# choose MLP1 units with the smallest removal cost bound
fc1, fb1, out1 = sd['blocks.1.fc.weight'], sd['blocks.1.fc.bias'], sd['blocks.1.out.weight']
w2, b2 = L(1, 'ln2')
ac1 = fc1 * w2; ac1 = ac1 - ac1.mean(1, keepdims=True)
ub1 = np.linalg.norm(ac1, axis=1) * np.sqrt(128) + fc1 @ b2 + fb1
Wh, wf, bfn = sd['head.weight'], sd['lnf.weight'], sd['lnf.bias']
Afull = Wh * wf; Afull = Afull - Afull.mean(1, keepdims=True); Afull = Afull - Afull.mean(0)
Adig = Afull[:10] - Afull[:10].mean(0)
cost = np.linalg.norm(Adig @ (out1 - out1.mean(0)), axis=0) * np.maximum(ub1, 0)
chosen = [int(j) for j in np.argsort(cost)[:len(units)]]
LOG['removed_units'] = chosen; LOG['removed_cost_bound'] = float(cost[chosen].sum()); LOG['total_cost_bound'] = float(cost.sum())
print('removed units cost bound %.2f of total %.2f' % (cost[chosen].sum(), cost.sum()))

# ---- addition-mode bound on |x1c| at answer positions ----
fc0E = sd['blocks.0.fc.weight']
relu0 = np.sqrt((np.maximum(ub0, 0) ** 2).sum())
Badd = max(np.linalg.norm(tok[t] + pos[p]) for t in range(13) for p in range(11))
Badd += sum(max(np.linalg.norm(P0[:, hs(h)] @ v0(h, t, p)) for t in range(13) for p in range(11) if t != MINUS) for h in range(4))
Badd += np.linalg.norm(pb0) + np.linalg.norm(E['blocks.0.out.weight'], 2) * relu0 + np.linalg.norm(bo0)
Badd += sum(np.linalg.norm(P1E[:, hs(h)] @ WvE[hs(h)] * w1, 2) * np.sqrt(128) + np.linalg.norm(P1E[:, hs(h)] @ (WvE[hs(h)] @ b1 + bvE[hs(h)])) for h in range(4))
Badd += np.linalg.norm(pb1E)
print('addition |x1| bound', Badd)
# ---- assemble units:  sigma*pre = s*(phi.x1 - (Q+k) nu) + lam_p * r.x1 + lam_g (nf.x1 - theta psi.x1),  nu = nf.x1/F_N
theta = F_N / P_0
fcN, fbN, outN = fc1.copy(), fb1.copy(), out1.copy()
GAMMA = None
udesc = []
for u, j in zip(units, chosen):
    i, kind, k = u
    if kind == 'R0':
        f = np.zeros(128); off = -1.0          # s*(0 + 1*nu)
    elif kind == 'lin' or kind == 'relu':
        f = phi[i]; off = Qi[i] + k
    # position gate: worst value at other answer positions
    worst_other = 0.0
    for p in range(7, 11):
        if i < 3 and p == 7 + i: continue
        if i == 3 and p == 10: continue
        if kind == 'R0':
            val = 1.0
        else:
            c, sp = phi_range(i, p); val = abs(c - k) + sp
        worst_other = max(worst_other, val)
    lam_p = worst_other + 2.0
    r = rvec[i]
    lam_g = 1.25 * (np.linalg.norm(f) + lam_p * np.linalg.norm(r)) * Badd / F_N
    uvec = f - off * nf / F_N + lam_p * r + lam_g * (nf - theta * psi)
    uvec = uvec - uvec.mean()            # all components are already orthogonal to ones; numerical hygiene
    fcN[j] = uvec / w2
    fbN[j] = -(uvec / w2) @ b2
    udesc.append(dict(unit=j, group=i, kind=kind, k=k, lam_p=lam_p, lam_g=lam_g, ufull=uvec))
# out1 columns: Afull_c o = coef (centred over 13 tokens), scaled by GAMMA
Apinv = np.linalg.pinv(Afull)
for d in udesc:
    cv = coef[(d['group'], d['kind'], d['k'])]
    d['o'] = Apinv @ (cv - cv.mean())
# ---- minus-mode magnitude bounds to pick GAMMA ----
xm_max = max(np.linalg.norm(x1ref(p, own)) for p in range(7, 11) for own in range(10))
xm_max += sum(max(np.linalg.norm(Hb[k][d] - Hb[k][0]) for d in range(10)) for k in Hb) + rho_hi * sum(max(np.linalg.norm(G[k][d]) for d in range(10)) for k in G) + np.linalg.norm(m3ref) * max(abs(rho_hi - 1), abs(rho_lo - 1))
xm_max += max(np.linalg.norm(tok[d] - tok[0]) for d in range(10))
sig_m_max = xm_max / np.sqrt(128)
keep = [j for j in range(512) if j not in chosen]
other_out = sum(np.linalg.norm(out1[:, j]) * max(ub1[j], 0) for j in keep)
rest = xm_max + other_out + np.linalg.norm(sd['blocks.1.out.bias'])
# V at an exact grid point = (GAMMA/sigma) * pinv(Afull) * onehot_c ; |pinv onehot| known
vmin = min(np.linalg.norm(Apinv @ (np.eye(13)[c] - 1 / 13)) for c in range(10))
GAMMA = 200.0 * rest * sig_m_max / vmin
print('minus |x1| bound %.1f, other-unit+x1 rest bound %.1f, GAMMA %.3g' % (xm_max, rest, GAMMA))
for d in udesc:
    outN[:, d['unit']] = GAMMA * d['o']
E['blocks.1.fc.weight'], E['blocks.1.fc.bias'], E['blocks.1.out.weight'] = fcN, fbN, outN
LOG['GAMMA'] = GAMMA; LOG['rest'] = rest
pickle.dump(dict(E=E, LOG=LOG, head_for=head_for, nf=nf, psi=psi, n2=n2, P_0=P_0, K=K, tok_minus=tok_minus, udesc=udesc,
                 phi=phi, Qi=Qi, rvec=rvec, coef=coef, Afull=Afull, Badd=Badd, xm_max=xm_max, chosen=chosen,
                 afeat=afeat, READ_POS=READ_POS), open(WS + 'scripts/E_final.pkl', 'wb'))
print('LOG', {k: v for k, v in LOG.items() if k not in ('removed_units',)})
