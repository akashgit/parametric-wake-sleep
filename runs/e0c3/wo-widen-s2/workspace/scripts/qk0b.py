import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
Wq, bq, Wk, bk, Wv, bv = qkv(0)
Q = L0 @ Wq.T + bq; K = L0 @ Wk.T + bk
for h in range(H):
    sl = slice(h * DH, (h + 1) * DH)
    print('HEAD', h)
    for p, (ja, jb) in [(7, (2, 6)), (8, (1, 5)), (9, (0, 4)), (10, (0, 4))]:
        dts = [12] if p == 7 else [0, 5, 9]
        for t in dts:
            sa = [Q[t, p, sl] @ K[d, ja, sl] / np.sqrt(DH) for d in range(10)]
            sb = [Q[t, p, sl] @ K[d, jb, sl] / np.sqrt(DH) for d in range(10)]
            print(f' p={p} dest={t} a:', np.array(sa), ' b:', np.array(sb))
