import sys; sys.path.insert(0, '/tmp/w')
from common import *
L = int(sys.argv[1]) if len(sys.argv) > 1 else 0
# attention preference from embedding-only (direct path) inputs: query position p, key position j
Wq, Wk, Wv, bq, bk, bv = qkv(L)
w1, b1 = sd[f'blocks.{L}.ln1.weight'], sd[f'blocks.{L}.ln1.bias']
def tokset(p):
    if p == 3: return [10]
    if p == 7: return [12]
    return list(range(10))
for h in range(4):
    sl = slice(32*h, 32*h+32)
    print('=== L%d head %d' % (L, h))
    for p in range(3, 11):
        rows = []
        for qt in tokset(p):
            xq = ln(T[qt] + P[p], w1, b1); q = Wq[sl] @ xq + bq[sl]
            sc = []
            for j in range(p+1):
                ks = [Wk[sl] @ ln(T[t] + P[j], w1, b1) + bk[sl] for t in tokset(j)]
                sc.append(np.mean([q @ k for k in ks]) / np.sqrt(32))
            sc = np.array(sc); a = np.exp(sc - sc.max()); a /= a.sum()
            rows.append(a)
        print(p, np.round(np.mean(rows, 0), 2))
