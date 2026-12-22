"""Design LN0 output at position 3 (i.e. tok['-']) so that, in block 0:
 - gathering heads at pos 3 attend hard to a2 (pos0), a1 (pos1), a0 (pos2)
 - flag head h_F at positions 4..10 attends hard to pos 3
All scores are computed from embedding-level vectors only (LN0 of tok+pos)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
import itertools, pickle

g0 = sd['blocks.0.ln1.weight']; b0 = sd['blocks.0.ln1.bias']
Wq, bq, Wk, bk, Wv, bv = qkv(0)
s32 = np.sqrt(DH)
def hq(h, l): sl = slice(h*DH, (h+1)*DH); return l @ Wq[sl].T + bq[sl]
def hk(h, l): sl = slice(h*DH, (h+1)*DH); return l @ Wk[sl].T + bk[sl]
DIG = range(10)
def toks_at(j):
    if j == 7: return [12]
    return list(DIG)

def build(hF, gmap, fF):
    """gmap: dict head->target pos for gathering at pos3; fF: target pos for hF's query at pos3"""
    rows = []  # each row: (a, c) meaning a.u + c >= M*s32  -> -a.u + M*s32 <= c
    # affine maps: q_h(3) = Wq_h (g0*u + b0) + bq_h = A_q u + c_q
    def Aq(h): sl = slice(h*DH, (h+1)*DH); return Wq[sl] * g0[None], Wq[sl] @ b0 + bq[sl]
    def Ak(h): sl = slice(h*DH, (h+1)*DH); return Wk[sl] * g0[None], Wk[sl] @ b0 + bk[sl]
    targets = dict(gmap); targets[hF] = fF
    for h, i in targets.items():
        A, c = Aq(h)
        for d in DIG:
            ki = hk(h, L0[d, i])
            for j in range(3):
                if j == i: continue
                for d2 in DIG:
                    kd = ki - hk(h, L0[d2, j])
                    rows.append((kd @ A, kd @ c))
    # flag head: queries at p>=4 prefer key at pos3
    A, c = Ak(hF)
    for p in range(4, 11):
        for x in toks_at(p):
            q = hq(hF, L0[x, p])
            for j in range(p + 1):
                if j == 3: continue
                for t in toks_at(j):
                    # key(3) - key(t,j) ; key(3) = A u + c
                    rows.append((q @ A, q @ c - q @ hk(hF, L0[t, j])))
    return rows

def solve(rows):
    n = D
    A_ub = []; b_ub = []
    for a, c in rows:
        A_ub.append(np.concatenate([-a, [s32]])); b_ub.append(c)
    A_ub = np.array(A_ub); b_ub = np.array(b_ub)
    obj = np.zeros(n + 1); obj[-1] = -1
    A_eq = np.concatenate([np.ones(n), [0]])[None]
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=[0],
                  bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    return res.x[:n], res.x[-1]

def margins(u, rows):
    return min((a @ u + c) / s32 for a, c in rows)

if __name__ == '__main__':
    best = None
    for hF in range(4):
        others = [h for h in range(4) if h != hF]
        for perm in itertools.permutations([0, 1, 2]):
            gmap = dict(zip(others, perm))
            for fF in range(3):
                rows = build(hF, gmap, fF)
                u, M = solve(rows)
                us = u / np.linalg.norm(u) * np.sqrt(D)
                Ms = margins(us, rows)
                print(hF, gmap, fF, 'LP M', round(M, 2), 'rescaled M', round(Ms, 2), flush=True)
                if best is None or Ms > best[0]:
                    best = (Ms, hF, gmap, fF, us)
    print('BEST', best[:4])
    pickle.dump(best, open(ROOT + 'scripts/design0.pkl', 'wb'))
