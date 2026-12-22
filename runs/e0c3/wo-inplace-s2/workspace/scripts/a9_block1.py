"""Heuristic block-1 attention table: scores computed from LN1_block1(tok + pos) only (ignores the
block-0 contributions to the residual), averaged over tokens.  Original weights."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
np.set_printoptions(precision=1, suppress=True, linewidth=220)
Wq, bq, Wk, bk, Wv, bv = qkv(1); w1, b1 = L(1, 'ln1')
def z(t, p): return ln(tok[t] + pos[p], w1, b1)
for h in range(4):
    s = slice(32 * h, 32 * h + 32); print('block-1 head', h)
    for qp in range(7, 11):
        row = [np.mean([(Wq[s] @ z(a, qp) + bq[s]) @ (Wk[s] @ z(c, kp) + bk[s]) / np.sqrt(32) for a in toks_at(qp) for c in toks_at(kp)]) for kp in range(qp + 1)]
        print(' ', qp, np.array(row), ' argmax', int(np.argmax(row)))
