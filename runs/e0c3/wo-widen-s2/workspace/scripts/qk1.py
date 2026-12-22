import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
# Embedding-level approximation of block-1 QK (ignores block-0 writes)
L1 = ln(E, sd['blocks.1.ln1.weight'], sd['blocks.1.ln1.bias'])
Wq, bq, Wk, bk, Wv, bv = qkv(1)
Q = L1 @ Wq.T + bq; K = L1 @ Wk.T + bk
dig = list(range(10))
for h in range(H):
    sl = slice(h * DH, (h + 1) * DH)
    print('HEAD', h)
    for p in range(7, 12):
        dt = [12] if p == 7 else dig
        row = []
        for j in range(p + 1):
            st = [10] if j == 3 else ([12] if j == 7 else dig)
            s = np.array([[Q[t, p, sl] @ K[u, j, sl] / np.sqrt(DH) for u in st] for t in dt])
            row.append((s.mean(), s.min(), s.max()))
        print(p, ' '.join(f'{m:5.1f}[{a:5.1f},{b:5.1f}]' for m, a, b in row))
# OV gains of block 0
Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
Wo = sd['blocks.0.proj.weight']
for h in range(H):
    sl = slice(h * DH, (h + 1) * DH)
    out = (L0 @ Wv0[sl].T + bv0[sl]) @ Wo[:, sl].T
    print('blk0 head', h, 'OV out norm mean', np.linalg.norm(out[:10, :7], axis=-1).mean(),
          'digit-varying part norm', np.linalg.norm(out[:10, 2] - out[:10, 2].mean(0), axis=-1).mean())
print('tok+pos norm', np.linalg.norm(E[:10, :7], axis=-1).mean())
