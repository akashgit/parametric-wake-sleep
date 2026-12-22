import json, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=200)
R = json.load(open('r1.json'))['outputs']
H = np.array([o['hidden'] for o in R]); L = np.array([o['logits'] for o in R])
h0 = H[0]
W0 = np.zeros((21, 64)); Bests = np.zeros((21, 64)); Bcnt = np.zeros((21, 64))
unknown = []
for i in range(21):
    hp1, hp2, hn1, hn2 = H[1 + 4 * i: 5 + 4 * i]
    for j in range(64):
        if hp1[j] > 0 and hp2[j] > 0:
            w = (hp2[j] - hp1[j]) / 100; W0[i, j] = w; Bests[i, j] += hp1[j] - 100 * w; Bcnt[i, j] += 1
        elif hn1[j] > 0 and hn2[j] > 0:
            w = -(hn2[j] - hn1[j]) / 100; W0[i, j] = w; Bests[i, j] += hn1[j] + 100 * w; Bcnt[i, j] += 1
        else:
            unknown.append((i, j))
print('unknown', unknown)
b0_est = Bests.sum(0) / np.maximum(Bcnt.sum(0), 1)
b0 = np.where(h0 > 0, h0, b0_est)
print('b0 diff where h0>0', np.abs(b0_est - h0)[h0 > 0].max())
print('b0', b0)
# check on add inputs
X = np.zeros((100, 21))
for a in range(10):
    for b in range(10):
        X[a * 10 + b, a] = 1; X[a * 10 + b, 10 + b] = 1
Hadd = H[85:]; Ladd = L[85:]
pred = np.maximum(X @ W0 + b0, 0)
print('recon err on add', np.abs(pred - Hadd).max())
np.savez('w0.npz', W0=W0, b0=b0)
print('add acc', (Ladd.argmax(1) == np.array([a + b for a in range(10) for b in range(10)])).mean())
print('dead on add', np.where(Hadd.max(0) == 0)[0])
print('rank Hadd', np.linalg.matrix_rank(np.c_[Hadd, np.ones(100)]))
