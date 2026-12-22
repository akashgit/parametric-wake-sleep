import sys; sys.path.insert(0, '/tmp/w')
from common import *
Wq, Wk, Wv, bq, bk, bv = qkv(0)
w1, b1 = sd['blocks.0.ln1.weight'], sd['blocks.0.ln1.bias']
Wo = sd['blocks.0.proj.weight']
def score(h, qt, qp, kt, kp):
    sl = slice(32*h, 32*h+32)
    q = Wq[sl] @ ln(T[qt] + P[qp], w1, b1) + bq[sl]
    k = Wk[sl] @ ln(T[kt] + P[kp], w1, b1) + bk[sl]
    return q @ k / np.sqrt(32)
def val(h, t, p):
    sl = slice(32*h, 32*h+32)
    return Wo[:, sl] @ (Wv[sl] @ ln(T[t] + P[p], w1, b1) + bv[sl])
for (qp, pa, pb, qts) in [(7, 2, 6, [12]), (8, 1, 5, [0, 5, 9]), (10, 0, 4, [0, 5, 9])]:
    print('query pos', qp)
    for h in range(4):
        for qt in qts:
            print(' h%d qtok %d  s(a,d)=' % (h, qt), np.round([score(h, qt, qp, t, pa) for t in range(10)], 1),
                  ' s(b,d)=', np.round([score(h, qt, qp, t, pb) for t in range(10)], 1))
    # positional distinguishability of values
    for h in range(4):
        Va = np.array([val(h, t, pa) for t in range(10)]); Vb = np.array([val(h, t, pb) for t in range(10)])
        print(' h%d |V(a,d)| %.2f  |V(a,d)-V(b,d)| mean %.2f  |V(a,d)-V(a,d\')| mean %.2f' % (
            h, np.linalg.norm(Va, axis=1).mean(), np.linalg.norm(Va - Vb, axis=1).mean(),
            np.mean([np.linalg.norm(Va[i] - Va[j]) for i in range(10) for j in range(10) if i != j])))
