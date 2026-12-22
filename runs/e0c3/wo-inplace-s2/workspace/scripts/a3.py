import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
np.set_printoptions(precision=1, suppress=True, linewidth=220)
# Embedding-level heuristic for block 1 positional preferences (ignores block-0 writes)
Wq, bq, Wk, bk, Wv, bv = qkv(1)
w, b = L(1, 'ln1')
def n1(t, p): return ln(tok[t] + pos[p], w, b)
for h in range(4):
    s = slice(32 * h, 32 * h + 32)
    print('head', h)
    for qp in range(3, 11):
        row = []
        for kp in range(qp + 1):
            sc = [(n1(a, qp) @ Wq[s].T + bq[s]) @ (n1(c, kp) @ Wk[s].T + bk[s]) / np.sqrt(32)
                  for a in toks_at(qp) for c in toks_at(kp)]
            row.append(np.mean(sc))
        print(qp, np.array(row))
# span / rank checks
w0, b0 = L(0, 'ln1')
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
S = np.vstack([w0 * tc[[0,1,2,3,4,5,6,7,8,9,10,12]], w0 * pc, b0[None]])
print('rank of + mode block0 input span', np.linalg.matrix_rank(S, 1e-6), S.shape)
S2 = np.vstack([S, w0 * tc[11]])
print('rank incl -', np.linalg.matrix_rank(S2, 1e-6))
