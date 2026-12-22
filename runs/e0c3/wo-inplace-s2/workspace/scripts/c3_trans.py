"""How well does each block-1 head's value path transmit each block-0 head's digit features (read from
position p) and the raw token embeddings?  Metric: min |phi| such that phi.(M feat[d]-M feat[0]) = d, d=1..9
(with the LN scale set to 1)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
P0 = sd['blocks.0.proj.weight']; Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
w1, b1 = L(1, 'ln1'); Wq1, bq1, Wk1, bk1, Wv1, bv1 = qkv(1); P1 = sd['blocks.1.proj.weight']
def cen(v): return v - v.mean()
def minphi(vs):
    V = np.array(vs); t = np.arange(1, 10.0)
    return np.sqrt(t @ np.linalg.solve(V @ V.T, t))
for hp in range(4):
    M = P1[:, 32*hp:32*hp+32] @ Wv1[32*hp:32*hp+32] * w1
    row = []
    for h in range(4):
        for p in (0, 1, 2):
            f = [P0[:, 32*h:32*h+32] @ (Wv0[32*h:32*h+32] @ nemb(d, p) + bv0[32*h:32*h+32]) for d in range(10)]
            row.append(minphi([M @ cen(f[d] - f[0]) for d in range(1, 10)]))
    tokr = minphi([M @ cen(tok[d] - tok[0]) for d in range(1, 10)])
    print('block-1 head', hp, 'a-feature min|phi| (rows h0..h3 x pos 0,1,2):', np.round(np.array(row).reshape(4, 3), 2).tolist(), ' raw token:', round(tokr, 3))
