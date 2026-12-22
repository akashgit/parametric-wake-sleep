import numpy as np, json
np.set_printoptions(precision=2, suppress=True, linewidth=200)
W0 = np.load('work/W0.npy'); b0 = np.load('work/b0.npy'); W1 = np.load('work/W1.npy'); b1 = np.load('work/b1.npy')
A, Bd = np.meshgrid(range(10), range(10), indexing='ij'); A = A.ravel(); Bd = Bd.ravel()
X = np.zeros((100, 21)); X[np.arange(100), A] = 1; X[np.arange(100), 10 + Bd] = 1
P = X @ W0 + b0; H = np.maximum(P, 0)
S = A + Bd
for j in [58, 31, 35, 28, 47, 15, 1, 9, 29, 30]:
    on = H[:, j] > 0.05
    print(j, 'fires on (a%2,b%2) / (a+b) mod:', {m: sorted(set(zip((A[on]) % m, (Bd[on]) % m))) for m in [2, 3, 4]}[ {58:2,31:2,35:2,28:2,47:2,15:4,1:4,9:3,29:3,30:3}[j] ], 'n', on.sum())
for j in [0, 19, 20, 26, 42, 51, 43, 36]:
    c = np.corrcoef(H[:, j], S)[0, 1]
    print(j, 'corr(h, a+b)=%.3f' % c, 'mean h by sum', np.array([H[S == s, j].mean() for s in range(19)]))
# sum-mod-3 for unit 29/30/9
for j in [9, 29, 30]:
    print(j, 'mean act by (a+b)%3', [H[S % 3 == r, j].mean() for r in range(3)], 'max std within class', max(H[S % 3 == r, j].std() for r in range(3)))
# verification probes
idx = np.random.default_rng(1).choice(100, 30, replace=False)
json.dump(X[idx].tolist(), open('work/p3.json', 'w')); np.save('work/idx3.npy', idx)
