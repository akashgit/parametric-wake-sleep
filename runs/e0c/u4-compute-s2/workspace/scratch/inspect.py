import numpy as np
d = np.load('B.npz'); W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
np.set_printoptions(precision=2, suppress=True, linewidth=200)
print(W0.shape, W1.shape)
print('op row', W0[20])
for k in range(64):
    pa = np.polyfit(range(10), W0[:10, k], 1); pb = np.polyfit(range(10), W0[10:20, k], 1)
    ra = W0[:10, k] - np.polyval(pa, range(10)); rb = W0[10:20, k] - np.polyval(pb, range(10))
    print(k, 'slopeA %.2f slopeB %.2f resA %.2f resB %.2f b0 %.2f' % (pa[0], pb[0], abs(ra).max(), abs(rb).max(), b0[k]), 'W1max %.2f' % np.abs(W1[k]).max())
X = np.array([np.r_[np.eye(10)[a], np.eye(10)[b], 0] for a in range(10) for b in range(10)])
H = np.maximum(X @ W0 + b0, 0); L = H @ W1 + b1
y = np.array([a + b for a in range(10) for b in range(10)])
print('acc', (L.argmax(1) == y).mean())
print('min margin', (L[range(100), y] - np.where(np.eye(19)[y] > 0, -1e9, L).max(1)).min())
print('dead units', [k for k in range(64) if H[:, k].max() <= 0])
