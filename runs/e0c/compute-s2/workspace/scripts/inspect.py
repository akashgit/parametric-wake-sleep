import numpy as np
d = np.load('B.npz')
W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
print(W0.shape, b0.shape, W1.shape, b1.shape)
X = []; S = []
for a in range(10):
    for b in range(10):
        x = np.zeros(21); x[a] = 1; x[10 + b] = 1; X.append(x); S.append(a + b)
X = np.array(X); S = np.array(S)
P = X @ W0 + b0; H = np.maximum(P, 0); L = H @ W1 + b1
print('acc', (L.argmax(1) == S).mean())
srt = np.sort(L, 1); print('min margin', (srt[:, -1] - srt[:, -2]).min())
print('max preact', P.max())
print('op row', np.round(W0[20], 2))
for j in range(64):
    sp = max(P[S == s, j].std() for s in range(19))
    print(j, 'withinSumStd %.3f' % sp, 'active', (P[:, j] > 0).sum(),
          'corrAB %.2f' % np.corrcoef(W0[:10, j], W0[10:20, j])[0, 1],
          '|W1| %.2f' % np.abs(W1[j]).max())
