"""Block-1: with a designed (z-dominated) query, how well can each head single out a target position j*
among natural sources (approximated by embedding-level keys LN1_1(tok+pos))?  Box LP on u (query LN dir)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
g1 = sd['blocks.1.ln1.weight']; b1 = sd['blocks.1.ln1.bias']
L1 = ln(E, g1, b1)
Wq, bq, Wk, bk, Wv, bv = qkv(1)
s32 = np.sqrt(DH)
def toks(j): return [12] if j == 7 else ([10, 11] if j == 3 else list(range(10)))
def sel(h, jstar, p):
    sl = slice(h*DH, (h+1)*DH)
    A = Wq[sl] * g1[None]; c = Wq[sl] @ b1 + bq[sl]
    K = lambda t, j: L1[t, j] @ Wk[sl].T + bk[sl]
    rows = []
    for t in toks(jstar):
        for j in range(p):           # competitors (excluding dest itself, which is designed)
            if j == jstar: continue
            for t2 in toks(j):
                kd = K(t, jstar) - K(t2, j); rows.append((kd @ A, kd @ c))
    n = D
    A_ub = np.array([np.concatenate([-a, [s32]]) for a, c0 in rows]); b_ub = np.array([c0 for a, c0 in rows])
    obj = np.zeros(n + 1); obj[-1] = -1
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, A_eq=np.concatenate([np.ones(n), [0]])[None], b_eq=[0],
                  bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    u = res.x[:n]; us = u / np.linalg.norm(u) * np.sqrt(D)
    return res.x[-1], min((a @ us + c0) / s32 for a, c0 in rows)
for h in range(4):
    out = []
    for p, js in [(7, [2, 6]), (8, [1, 5, 2, 6]), (9, [0, 4, 1, 5])]:
        for j in js:
            m, ms = sel(h, j, p); out.append(f'p{p}->j{j}:{ms:.1f}')
    print('head', h, ' '.join(out), flush=True)
