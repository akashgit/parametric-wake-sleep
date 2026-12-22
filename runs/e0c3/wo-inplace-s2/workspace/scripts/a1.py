import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
np.set_printoptions(precision=1, suppress=True, linewidth=220)
Wq, bq, Wk, bk, Wv, bv = qkv(0)
for h in range(4):
    s = slice(32 * h, 32 * h + 32)
    print('head', h)
    for qp in range(3, 11):
        row = []
        for kp in range(qp + 1):
            sc = [(nemb(a, qp) @ Wq[s].T + bq[s]) @ (nemb(c, kp) @ Wk[s].T + bk[s]) / np.sqrt(32)
                  for a in toks_at(qp) for c in toks_at(kp)]
            row.append(np.mean(sc))
        print(qp, np.array(row))
