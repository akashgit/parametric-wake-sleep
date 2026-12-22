import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
import scipy.linalg as sla
out0 = sd['blocks.0.out.weight']
N = out0 @ out0.T
print('out0 sv min', np.linalg.svd(out0, compute_uv=False)[-5:])
Wq, bq, Wk, bk, Wv, bv = qkv(1)
g1 = sd['blocks.1.ln1.weight']; Wo = sd['blocks.1.proj.weight']
for h in range(H):
    sl = slice(h * DH, (h + 1) * DH)
    OV = Wo[:, sl] @ Wv[sl] * g1[None, :]
    S = OV @ OV.T
    w, V = sla.eigh(S, N + 1e-9 * np.eye(D))
    print('head', h, 'top gen-eig ratios sqrt', np.sqrt(np.maximum(w[-6:], 0))[::-1])
