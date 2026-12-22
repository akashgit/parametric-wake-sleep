"""Stage 2: MLP0 off in '-' mode (exact null-space reader), project flag/ref channels out of downstream writers,
Stage 3: steer block-1 heads in '-' mode via the exact flag channel."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
import pickle, itertools
from scipy.optimize import linprog
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
E = pickle.load(open(WS + 'scripts/E_stage1.pkl', 'rb'))
st = np.load(WS + 'scripts/stage1.npz')
nf, psi, n2, P_0, K, tok_minus, self3 = st['nf'], st['psi'], st['n2'], float(st['P_0']), st['K'], st['tok_minus'], st['self3']
afeat = [st['a0f'], st['a1f'], st['a2f']]   # head j reads position j: j=0 -> a2, j=1 -> a1, j=2 -> a0
EQ = 12; sqrt32 = np.sqrt(32.0)
def lnfun(x, w, b):
    xc = x - x.mean(-1, keepdims=True); s = np.sqrt((xc ** 2).mean(-1, keepdims=True) + 1e-5)
    return xc / s * w + b
def toks(p): return [EQ] if p == 7 else list(range(10))

# ---------------- Stage 2a: MLP0 forced off wherever n2 flag present (exact: n2 is orthogonal to every '+' write before MLP0)
w20, b20 = L(0, 'ln2'); fc0 = sd['blocks.0.fc.weight']; fb0 = sd['blocks.0.fc.bias']
a = fc0 * w20; ac = a - a.mean(1, keepdims=True)
ub0 = np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc0 @ b20 + fb0      # max pre-activation over ALL LN outputs
pb0 = sd['blocks.0.proj.bias']
def x_bans_attn(t, p): return tok[t] + pos[p] + K + pb0
def x3_attn(av): return tok_minus + pos[3] + sum(afeat[j][av[j]] for j in range(3)) + self3 + pb0
def nu(x, v):   # v . x_c / sigma(x)
    xc = x - x.mean(); return (v @ xc) / np.sqrt((xc ** 2).mean() + 1e-5)
nus = [nu(x_bans_attn(t, p), n2) for p in range(4, 11) for t in toks(p)]
# position 3: n2.x3c independent of a (a-features orthogonal to N); sigma depends on a -> bound with extremes over each digit
nus3 = [nu(x3_attn((d, d2, d3)), n2) for d in (0, 9) for d2 in (0, 9) for d3 in (0, 9)]
nu_min = min(min(nus), min(nus3)) * 0.98
print('n2 flag after LN (min over - positions):', round(nu_min, 3))
g = -(ub0 + 4.0) / nu_min
reader = n2 / w20
E['blocks.0.fc.weight'] = fc0 + np.outer(g, reader)
E['blocks.0.fc.bias'] = fb0 - g * (reader @ b20)
# check '+' exactness: reader . LN2(x) - reader.b2 = n2.x_c/sigma = 0 for every + residual (span orthogonal to n2)
# ---------------- Stage 2b: project nf (cols+bias) and psi (cols only) out of out0 and block-1 proj
def proj_out(M, v): return M - np.outer(v, v @ M)
E['blocks.0.out.weight'] = proj_out(proj_out(sd['blocks.0.out.weight'], nf), psi)
E['blocks.0.out.bias'] = sd['blocks.0.out.bias'] - nf * (nf @ sd['blocks.0.out.bias'])
E['blocks.1.proj.weight'] = proj_out(proj_out(sd['blocks.1.proj.weight'], nf), psi)
E['blocks.1.proj.bias'] = sd['blocks.1.proj.bias'] - nf * (nf @ sd['blocks.1.proj.bias'])
bo0 = E['blocks.0.out.bias']
print('psi . (out0 bias + proj1 bias) =', psi @ (bo0 + E['blocks.1.proj.bias']), ' (P_0 =', P_0, ')')

# '-'-mode residuals at block-1 input (MLP0 fully off -> contributes its bias only)
def xb(t, p): return x_bans_attn(t, p) + bo0          # b positions 4..6 and answer positions 7..10
def x3(av): return x3_attn(av) + bo0
x3bar = x3((0, 0, 0)) + sum(afeat[j].mean(0) - afeat[j][0] for j in range(3))   # mean a-feature point

# ---------------- Stage 3: block-1 steering
w1, b1 = L(1, 'ln1')
Wq1, bq1, Wk1, bk1, Wv1, bv1 = qkv(1)
def z1(x): return lnfun(x, w1, b1)
def qtr(h, x): s = slice(32*h, 32*h+32); return Wq1[s] @ z1(x) + bq1[s]
def ktr(h, x): s = slice(32*h, 32*h+32); return Wk1[s] @ z1(x) + bk1[s]
# key/query sets
Q = [(i, c, xb(c, 7 + i)) for i in range(4) for c in toks(7 + i)]
keysets = {3: [x3bar] + [x3(tuple(np.random.RandomState(s).randint(0, 10, 3))) for s in range(12)]}
for p in range(4, 11): keysets[p] = [xb(t, p) for t in toks(p)]
nuq = {id(x): nu(x, nf) for (_, _, x) in Q}
print('nf flag nu: answer', np.round([nu(x, nf) for (_, _, x) in Q][:3], 3), 'b', round(nu(xb(3, 5), nf), 3), 'pos3', round(nu(x3bar, nf), 3))
# bound on any key norm at a positions (unconstrained LN output)
Bk = []
for h in range(4):
    s = slice(32*h, 32*h+32)
    A_ = Wk1[s] * w1
    Bk.append(np.linalg.norm(A_, 2) * np.sqrt(128) + np.linalg.norm(Wk1[s] @ b1 + bk1[s]))
print('a-key norm bounds', np.round(Bk, 2))

def design_e(h, T):
    """LP for e: discrimination of target position T over all other '-' positions, using nu_q * e.(k_T - k_C)."""
    rows, rhs = [], []
    for (i, c, xq) in Q:
        pq = 7 + i
        q = qtr(h, xq); nq = nu(xq, nf)
        comps = [p for p in range(3, pq + 1) if p != T]
        for xT in keysets[T]:
            kT = ktr(h, xT)
            for p in comps:
                for xC in keysets[p]:
                    kC = ktr(h, xC)
                    # nq*e.(kT-kC) + q.(kT-kC) >= t*sqrt32
                    rows.append(np.concatenate([-nq * (kT - kC), [sqrt32]])); rhs.append(q @ (kT - kC))
    rows = np.array(rows); rhs = np.array(rhs)
    c = np.zeros(33); c[-1] = -1
    res = linprog(c, A_ub=rows, b_ub=rhs, bounds=[(-1, 1)] * 32 + [(None, None)], method='highs')
    return res.x[:32], res.x[-1]

roles = [3, 4, 5, 6]
tab = {}
for h in range(4):
    for T in roles:
        e, t = design_e(h, T); tab[(h, T)] = (e, t)
        print('head', h, 'target', T, 'LP margin with |e|_inf<=1:', round(t, 3))
best = max(itertools.permutations(range(4)), key=lambda perm: min(tab[(perm[k], roles[k])][1] for k in range(4)))
print('assignment (head for targets 3,4,5,6):', best)
pickle.dump(dict(E=E, tab=tab, best=best, Bk=Bk), open(WS + 'scripts/E_stage2.pkl', 'wb'))
