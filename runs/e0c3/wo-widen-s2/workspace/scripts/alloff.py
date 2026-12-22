import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
# Is there an LN-output direction that switches off all existing MLP units of block i?
for i in range(2):
    fc = sd[f'blocks.{i}.fc.weight']; b = sd[f'blocks.{i}.fc.bias']
    g = sd[f'blocks.{i}.ln2.weight']; be = sd[f'blocks.{i}.ln2.bias']
    A = fc * g[None]               # acts on normalized centered vector u (norm sqrt(128))
    c = fc @ be + b
    print('blk', i, 'fc bias stats: frac negative', (b < 0).mean(), 'c range', c.min(), c.max())
    # LP: maximize t s.t. A u + c <= -t, -1<=u<=1 (box), sum u = 0
    n = D
    obj = np.zeros(n + 1); obj[-1] = -1
    A_ub = np.hstack([A, np.ones((A.shape[0], 1))]); b_ub = -c
    A_eq = np.hstack([np.ones((1, n)), np.zeros((1, 1))]); b_eq = [0]
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    u = res.x[:n]; t = res.x[-1]
    print('  box LP margin t =', t, ' |u| =', np.linalg.norm(u), '(LN output norm would be', np.sqrt(128), ')')
    # rescale u to norm sqrt(128)
    us = u / np.linalg.norm(u) * np.sqrt(128)
    pre = A @ us + c
    print('  rescaled: max pre-activation', pre.max(), 'num >0', (pre > 0).sum())
