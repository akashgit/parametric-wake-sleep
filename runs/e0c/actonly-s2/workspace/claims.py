import numpy as np
d = np.load('w0.npz'); W0, b0 = d['W0'], d['b0']
e = np.load('w1.npz'); W1, b1 = e['W1'], e['b1']
a = np.repeat(np.arange(10), 10); b = np.tile(np.arange(10), 10); s = a + b
P = W0[a] + W0[10 + b] + b0; H = np.maximum(P, 0)
for j in range(64):
    fire = H[:, j] > 1e-6
    desc = None
    for t in range(19):
        if np.array_equal(fire, s >= t): desc = f'fires iff a+b >= {t}'
        if np.array_equal(fire, s <= t): desc = desc or f'fires iff a+b <= {t}'
    for k in (2, 3, 4, 5):
        for r in range(k):
            if desc is None and np.array_equal(fire, s % k == r): desc = f'fires iff (a+b) mod {k} == {r}'
        sets = [r for r in range(k) if fire[s % k == r].all()]
        if desc is None and np.array_equal(fire, np.isin(s % k, sets)): desc = f'fires iff (a+b) mod {k} in {sets}'
    corr = np.corrcoef(H[:, j], s)[0, 1] if H[:, j].std() > 0 else 0
    # how well is activation a function of a+b only?
    wss = np.mean([H[s == t, j].std() for t in range(19)])
    pk = np.argmax(W1[j])
    if desc or abs(corr) > 0.95:
        print(j, desc, 'corr(h,a+b)=%.3f' % corr, 'within-sum std %.3f' % wss, 'top class', pk)
