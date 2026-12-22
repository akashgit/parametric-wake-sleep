import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
np.set_printoptions(precision=2, suppress=True, linewidth=220)
Wq, bq, Wk, bk, Wv, bv = qkv(0)
# digit dependence of key score at relevant positions, per query position (query token fixed: '=' at 7, else digit avg)
for h in range(4):
    s = slice(32 * h, 32 * h + 32)
    print('head', h)
    for qp, kps in [(7, [2, 6, 3, 7]), (8, [1, 5, 3, 7, 8]), (9, [0, 4, 3, 7]), (10, [0, 4, 3, 7, 10])]:
        for qt in toks_at(qp)[:3]:
            q = nemb(qt, qp) @ Wq[s].T + bq[s]
            for kp in kps:
                print('  q', qp, 'qt', qt, 'k', kp, np.array([q @ (nemb(c, kp) @ Wk[s].T + bk[s]) / np.sqrt(32) for c in toks_at(kp)]))
