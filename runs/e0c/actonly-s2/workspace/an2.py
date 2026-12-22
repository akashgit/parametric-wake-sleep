import json, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=220)
d = np.load('w0.npz'); W0, b0 = d['W0'], d['b0']
R = json.load(open('r1.json'))['outputs']
H = np.array([o['hidden'] for o in R]); L = np.array([o['logits'] for o in R])
Hadd, Ladd = H[85:], L[85:]
print('op row', W0[20])
A = W0[:10]; B = W0[10:20]
print('corr A vs B per unit', np.round([np.corrcoef(A[:, j], B[:, j])[0, 1] for j in range(64)], 2))
# W1 read-off: exact square system from 65 independent add probes
Haug = np.c_[Hadd, np.ones(100)]
sol = np.linalg.solve(Haug[:65].T @ Haug[:65], Haug[:65].T @ Ladd[:65]) if False else None
idx = []
for k in range(100):
    if np.linalg.matrix_rank(Haug[idx + [k]]) == len(idx) + 1: idx.append(k)
    if len(idx) == 65: break
M = np.linalg.solve(Haug[idx], Ladd[idx])
W1, b1 = M[:64], M[64]
print('logit recon err all add', np.abs(Haug @ M - Ladd).max())
print('logit recon err scaled probes', np.abs(np.c_[H[:85], np.ones(85)] @ M - L[:85]).max())
np.savez('w1.npz', W1=W1, b1=b1)
# margins on add
s = np.array([a + b for a in range(10) for b in range(10)])
mar = [Ladd[k, s[k]] - np.max(np.delete(Ladd[k], s[k])) for k in range(100)]
print('min add margin', min(mar))
# is unit fn of a+b? check how much A[a]+B[b] depends on a+b only
pre = (np.arange(10)[:, None] + np.arange(10)[None]).ravel()
X = np.zeros((100, 21))
for a in range(10):
    for b in range(10): X[a * 10 + b, a] = 1; X[a * 10 + b, 10 + b] = 1
P = X @ W0 + b0
for j in range(64):
    # within-sum std of preactivation
    st = np.mean([P[pre == t, j].std() for t in range(19)])
    print(j, 'A', A[:, j], 'B', B[:, j], 'withinSumStd %.3f' % st, 'range %.2f' % np.ptp(P[:, j]))
