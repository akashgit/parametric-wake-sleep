"""Find residual directions x (unit) for which B's existing block-0 MLP is as quiet as possible
when x dominates the residual: pre_i = fc_i . (g2 * sqrt(128) x + b2) + b_i   (x zero-mean, unit norm)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import minimize
sub = np.load(ROOT + 'scripts/subspaces.npz')
def quiet(i, basis, trials=6, seed=0):
    fc = sd[f'blocks.{i}.fc.weight']; b = sd[f'blocks.{i}.fc.bias']
    g = sd[f'blocks.{i}.ln2.weight']; be = sd[f'blocks.{i}.ln2.bias']
    out = sd[f'blocks.{i}.out.weight']
    A = fc * g[None] * np.sqrt(D); c = fc @ be + b
    k = basis.shape[1]
    def xof(y):
        x = basis @ y; x = x - x.mean(); return x / np.linalg.norm(x)
    def f(y, beta=20.0):
        pre = A @ xof(y) + c
        return np.sum(np.logaddexp(0, beta * pre)) / beta
    rng = np.random.default_rng(seed); best = None
    for t in range(trials):
        r = minimize(f, rng.normal(size=k), method='L-BFGS-B', options={'maxiter': 5000})
        x = xof(r.x); pre = A @ x + c
        val = np.maximum(pre, 0)
        rec = (val.sum(), (pre > 0).sum(), pre.max(), np.linalg.norm(out @ val), x)
        if best is None or rec[0] < best[0]: best = rec
    return best
if __name__ == '__main__':
    for name, basis in [('free', np.eye(D)), ('Vadd_perp', sub['BVc'])]:
        s, n, m, on, x = quiet(0, basis)
        print(f'blk0 {name}: sum relu={s:.3f} #active={n} max pre={m:.3f} ||out@h||={on:.3f}')
        np.save(ROOT + f'scripts/quiet0_{name}.npy', x)
