"""Quiet gate directions for block 0: unit, zero-mean residual directions x such that
 (a) B's block-0 MLP is nearly silent when x dominates its input (weight algebra on fc0 rows),
 (b) x has a component of size >= phi outside V_add (so a cos-gate on x is provably < 1 in addition mode),
 (c) the two directions (QF: for positions >=4, Q3: for position 3 / token '-') are orthogonal."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import minimize
sub = np.load(ROOT + 'scripts/subspaces.npz'); BV, BVc = sub['BV'], sub['BVc']
fc = sd['blocks.0.fc.weight']; b = sd['blocks.0.fc.bias']
g = sd['blocks.0.ln2.weight']; be = sd['blocks.0.ln2.bias']
A = fc * g[None] * np.sqrt(D); c = fc @ be + b
PHI = 0.6
def find(avoid, seed):
    def xof(v):
        x = v - v.mean()
        for a in avoid: x = x - (x @ a) * a
        return x / np.linalg.norm(x)
    def f(v, beta=20.0):
        x = xof(v); pre = A @ x + c
        perp = np.linalg.norm(BVc.T @ x)
        return np.sum(np.logaddexp(0, beta * pre)) / beta + 200 * max(0, PHI - perp) ** 2
    rng = np.random.default_rng(seed); best = None
    for t in range(6):
        v0 = rng.normal(size=D) + 3 * (BVc @ rng.normal(size=BVc.shape[1]))
        r = minimize(f, v0, method='L-BFGS-B', options={'maxiter': 8000})
        if best is None or r.fun < best[0]: best = (r.fun, xof(r.x))
    x = best[1]; pre = A @ x + c
    print(f'sum relu={np.maximum(pre,0).sum():.3f} #active={(pre>0).sum()} max pre={pre.max():.3f} '
          f'perp={np.linalg.norm(BVc.T @ x):.3f} cos_add_max={np.linalg.norm(BV.T @ x):.3f}')
    return x
QF = find([], 0)
Q3 = find([QF], 1)
np.savez(ROOT + 'scripts/quiet_dirs.npz', QF=QF, Q3=Q3)
