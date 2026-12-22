import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
N = np.load('/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts/null_dirs.npy')
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']; bo0 = sd['blocks.0.out.bias']; pb1 = sd['blocks.1.proj.bias']
w1, b1 = L(1, 'ln1'); w2, b2 = L(1, 'ln2'); wf = sd['lnf.weight']
Wq1, bq1, Wk1, bk1, Wv1, bv1 = qkv(1)
fc1 = sd['blocks.1.fc.weight']; head = sd['head.weight']
# cost of projecting direction v out of out0 and P1 ~ ||v^T out0||^2 + ||v^T P1||^2
C = N.T @ out0 @ out0.T @ N + N.T @ P1 @ P1.T @ N
ev, evec = np.linalg.eigh(C)
print('projection-cost eigenvalues in N', ev)
# reader sensitivity of a constant offset along v (for psi bias): |Wq1 (w1*v)|, |fc1 (w2*v)|, |head (wf*v)|
for k in range(4):
    v = N @ evec[:, k]
    print(k, 'cost', ev[k].round(4), 'bias proj', (v @ (bo0 + pb1)).round(4),
          'sens q/k/v', np.linalg.norm(sd['blocks.1.qkv.weight'] @ (w1 * v)).round(3), 'fc1', np.linalg.norm(fc1 @ (w2 * v)).round(3),
          'head', np.linalg.norm(head @ (wf * v)).round(3))
print('min |w2|,|w1|', np.abs(w2).min(), np.abs(w1).min(), np.abs(sd['blocks.0.ln2.weight']).min())
print('P0 cond', np.linalg.cond(sd['blocks.0.proj.weight']))
