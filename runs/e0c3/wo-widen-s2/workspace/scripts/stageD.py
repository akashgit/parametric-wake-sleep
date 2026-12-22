"""Stage D: block-1 routing design (sub mode). All designed residuals are dominated by vectors we write,
so LN1 outputs are designed: l = g1*sqrt(128)*xhat + b1.
Sources: pos3 (a-codes), pos4..6 (b-codes); dests 7..10.
Head roles at dest p=7+k:  h0 -> pos3 (reads a_k), h2 -> pos3 (reads a_{k-1}), h1 -> pos 6-k (b_k), h3 -> pos 7-k (b_{k-1})."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
import pickle
g1 = sd['blocks.1.ln1.weight']; b1 = sd['blocks.1.ln1.bias']
Wq, bq, Wk, bk, Wv, bv = qkv(1)
gf = sd['lnf.weight']; Hd = sd['head.weight']
s32 = np.sqrt(DH); R128 = np.sqrt(D)
L1nat = ln(E, g1, b1)        # embedding-level approximation of natural LN1 outputs (positions 0..2)
def sl(h): return slice(h*DH, (h+1)*DH)
def key(h, xhat): return Wk[sl(h)] @ (g1 * R128 * xhat + b1) + bk[sl(h)]
FT = {3: 0.6, 4: 0.75, 5: 0.75, 6: 0.75}     # tag fraction of source LN direction
TARGET = {7: {0: 3, 2: 3, 1: 6, 3: 6}, 8: {0: 3, 2: 3, 1: 5, 3: 6}, 9: {0: 3, 2: 3, 1: 4, 3: 5}, 10: {0: 3, 2: 3, 1: 4, 3: 4}}

def zm_unit(v): v = v - v.mean(); return v / np.linalg.norm(v)

def design_dest(p, srcdir, prevdest, M_nat_extra=0.0):
    """LP over u = sqrt(128)*s_p (box) maximizing min margin (logits)."""
    n = D; rows = []; offs = []
    for h in range(4):
        A = Wq[sl(h)] * g1[None]; c = Wq[sl(h)] @ b1 + bq[sl(h)]
        T = TARGET[p][h]
        kT = key(h, FT[T] * srcdir[T])
        comps = [key(h, FT[s] * srcdir[s]) for s in srcdir if s != T]
        comps += [key(h, prevdest[q]) for q in prevdest]
        comps += [Wk[sl(h)] @ L1nat[t, j] + bk[sl(h)] for j in range(3) for t in range(10)]
        for kc in comps:
            kd = (kT - kc) / s32
            rows.append(kd @ A); offs.append(kd @ c)
    rows = np.array(rows); offs = np.array(offs)
    A_ub = np.hstack([-rows, np.ones((len(rows), 1))]); b_ub = offs
    Aeq = [np.concatenate([np.ones(n), [0]])]
    for r in (Hd * gf[None]):
        Aeq.append(np.concatenate([r, [0]]))
    Aeq = np.array(Aeq); beq = np.zeros(len(Aeq))
    obj = np.zeros(n + 1); obj[-1] = -1
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, A_eq=Aeq, b_eq=beq, bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    u = res.x[:n]; xh = zm_unit(u)
    marg = (rows @ (R128 * xh) + offs).min()
    return xh, res.x[-1], marg

if __name__ == '__main__':
    rng = np.random.default_rng(0)
    best = None
    for trial in range(6):
        M = rng.normal(size=(D, 4)); M -= M.mean(0)
        Qm, _ = np.linalg.qr(M)
        srcdir = {3: Qm[:, 0], 4: Qm[:, 1], 5: Qm[:, 2], 6: Qm[:, 3]}
        prev = {}; margins = {}
        for p in [7, 8, 9, 10]:
            xh, t, m = design_dest(p, srcdir, prev)
            prev[p] = xh; margins[p] = round(m, 2)
        print('trial', trial, 'margins (logits, full-norm)', margins, flush=True)
        mm = min(margins.values())
        if best is None or mm > best[0]: best = (mm, srcdir, prev)
    pickle.dump(best, open(ROOT + 'scripts/stageD.pkl', 'wb'))
