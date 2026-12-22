import numpy as np
d = np.load('B.npz')
W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
np.set_printoptions(precision=2, suppress=True, linewidth=150)
A = np.repeat(np.arange(10), 10); Bv = np.tile(np.arange(10), 10); S = A + Bv
P = W0[A] + W0[10 + Bv] + b0
for j in [0, 19, 20, 26, 36, 42, 43, 51, 15, 31, 47, 58]:
    print('unit', j, 'Wa', W0[:10, j], 'Wb', W0[10:20, j], 'b0 %.2f' % b0[j])
    fires = [(P[S == s, j] > 0).mean() for s in range(19)]
    print('   frac firing by sum', np.round(fires, 2))
    print('   W1 row', W1[j])
# overall: how much of the logit is a function of a+b
H = np.maximum(P, 0); L = H @ W1 + b1
srt = np.sort(L, 1); m = srt[:, -1] - srt[:, -2]
print('margin by sum', [round(m[S == s].min(), 2) for s in range(19)])
print('per-unit max preact', P.max(0))
