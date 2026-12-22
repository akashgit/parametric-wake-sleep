import sys; sys.path.insert(0, '/tmp/w')
from common import *
# score dependence on key token for pos7 query (fixed '=') etc.
Wq, Wk, Wv, bq, bk, bv = qkv(0)
w1, b1 = sd['blocks.0.ln1.weight'], sd['blocks.0.ln1.bias']
def score(h, qt, qp, kt, kp):
    sl = slice(32*h, 32*h+32)
    q = Wq[sl] @ ln(T[qt] + P[qp], w1, b1) + bq[sl]
    k = Wk[sl] @ ln(T[kt] + P[kp], w1, b1) + bk[sl]
    return q @ k / np.sqrt(32)
for (qp, pa, pb) in [(7, 2, 6), (8, 1, 5), (10, 0, 4), (4, 0, 4), (5, 1, 5), (6, 2, 6)]:
    print('query pos', qp)
    for h in range(4):
        qts = [12] if qp == 7 else range(10)
        sa = np.array([[score(h, qt, qp, t, pa) for t in range(10)] for qt in qts])
        sb = np.array([[score(h, qt, qp, t, pb) for t in range(10)] for qt in qts])
        oth = [np.mean([score(h, qt, qp, 10 if j == 3 else (12 if j == 7 else 5), j) for qt in qts]) for j in range(qp+1) if j not in (pa, pb)]
        print(' h%d a-scores range %.2f..%.2f (spread over key tok, mean over qtok %.2f)  b-scores %.2f..%.2f  max other %.2f' % (
            h, sa.mean(0).min(), sa.mean(0).max(), (sa.max(1)-sa.min(1)).mean(), sb.mean(0).min(), sb.mean(0).max(), max(oth)))
