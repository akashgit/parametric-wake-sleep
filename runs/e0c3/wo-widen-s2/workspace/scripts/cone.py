import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
for i in range(2):
    fc = sd[f'blocks.{i}.fc.weight']; b = sd[f'blocks.{i}.fc.bias']
    g = sd[f'blocks.{i}.ln2.weight']; be = sd[f'blocks.{i}.ln2.bias']
    A = fc * g[None]; c = fc @ be + b
    n = D
    obj = np.zeros(n + 1); obj[-1] = -1
    A_ub = np.hstack([A, np.ones((A.shape[0], 1))]); b_ub = np.zeros(A.shape[0])
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, A_eq=np.concatenate([np.ones(n), [0]])[None], b_eq=[0],
                  bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    v = res.x[:n]; t = res.x[-1]
    u = v / np.linalg.norm(v) * np.sqrt(D)
    pre = A @ u + c
    print(f'blk{i}: cone LP t={t:.4f}; at full norm: max pre={pre.max():.3f}, #pos={(pre>0).sum()}, sum relu={np.maximum(pre,0).sum():.3f}')
