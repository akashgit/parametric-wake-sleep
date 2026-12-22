import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
Wq, bq, Wk, bk, Wv, bv = qkv(0)
Q = L0 @ Wq.T + bq; K = L0 @ Wk.T + bk
dig = list(range(10))
for h in range(H):
    sl = slice(h * DH, (h + 1) * DH)
    print('HEAD', h)
    for p in range(3, 12):
        dt = [12] if p == 7 else ([11, 10] if p == 3 else dig)
        row = []
        for j in range(p + 1):
            st = [10, 11] if j == 3 else ([12] if j == 7 else dig)
            s = np.array([[Q[t, p, sl] @ K[u, j, sl] / np.sqrt(DH) for u in st] for t in dt])
            row.append((s.mean(), s.min(), s.max()))
        print(p, ' '.join(f'{m:5.1f}[{a:5.1f},{b:5.1f}]' for m, a, b in row))
