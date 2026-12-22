"""Stage B: block-0 attention edits (all edits act only on N = complement of span{LN0 inputs seen in addition}).
tok['-'] := LAM3 * Q3   (huge; LN0 at pos 3 ~ sqrt(128) g0*Q3 + b0)
Per head h:  k_h(3) huge so every natural query at positions 4..10 attends pos 3 hard;
             q_h(3) huge so head h at pos 3 attends a single a-digit position (gathering);
             v_h(3) chosen so the summed attention output at positions >=4 is F = LAMF * QF."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import linprog
import itertools, pickle
sub = np.load(ROOT + 'scripts/subspaces.npz'); BN = sub['BN']
qd = np.load(ROOT + 'scripts/quiet_dirs.npz'); QF, Q3 = qd['QF'], qd['Q3']
LAM3 = 1.0e5; LAMF = 1.0e5
g0 = sd['blocks.0.ln1.weight']; b0 = sd['blocks.0.ln1.bias']
Wq, bq, Wk, bk, Wv, bv = qkv(0)
Wo = sd['blocks.0.proj.weight']; bo = sd['blocks.0.proj.bias']
s32 = np.sqrt(DH)
tok11 = LAM3 * Q3
L3 = ln(tok11 + P[3], g0, b0)
nN = BN @ (BN.T @ L3)                 # component of L3 in N
pN = nN / np.linalg.norm(nN)
den = pN @ L3                          # = ||nN||
def sl(h): return slice(h*DH, (h+1)*DH)
def toks_at(j): return [12] if j == 7 else list(range(10))
Kn = {h: L0 @ Wk[sl(h)].T + bk[sl(h)] for h in range(4)}
Qn = {h: L0 @ Wq[sl(h)].T + bq[sl(h)] for h in range(4)}
qn3 = {h: Wq[sl(h)] @ L3 + bq[sl(h)] for h in range(4)}
kn3 = {h: Wk[sl(h)] @ L3 + bk[sl(h)] for h in range(4)}
vn3 = {h: Wv[sl(h)] @ L3 + bv[sl(h)] for h in range(4)}
MARGIN = 40.0   # logits

def lp_dir(G, off, nvar=DH):
    """maximize t s.t. G x >= t + off  (rows), |x|inf<=1. returns x,t"""
    n = nvar
    A_ub = np.hstack([-G, np.ones((G.shape[0], 1))]); b_ub = -off
    obj = np.zeros(n + 1); obj[-1] = -1
    r = linprog(obj, A_ub=A_ub, b_ub=b_ub, bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    return r.x[:n], r.x[-1]

def design_key(h):
    rows, offs = [], []
    for p in range(4, 11):
        for x in toks_at(p):
            q = Qn[h][x, p]
            best_src = max(q @ Kn[h][t, j] for j in range(p + 1) if j != 3 for t in toks_at(j))
            rows.append(q); offs.append(best_src - q @ kn3[h])
    G = np.array(rows) / s32; off = np.array(offs) / s32
    x, t = lp_dir(G, np.zeros_like(off))       # direction with min_q q.x maximal
    assert t > 0, ('no positive key direction', h, t)
    # scale so that every context beats all natural sources by MARGIN
    lam = max((MARGIN + off[i]) / (G[i] @ x) for i in range(len(off)))
    return lam * x, t

def design_query_gather(h, i, kself):
    rows, offs = [], []
    for d in range(10):
        for j in range(3):
            if j == i: continue
            for d2 in range(10):
                kd = Kn[h][d, i] - Kn[h][d2, j]; rows.append(kd); offs.append(-(qn3[h] @ kd))
        kd = Kn[h][d, i] - kself; rows.append(kd); offs.append(-(qn3[h] @ kd))
    G = np.array(rows) / s32; off = np.array(offs) / s32
    x, t = lp_dir(G, np.zeros_like(off))
    if t <= 0: return None, t
    lam = max((MARGIN - off[r]) / (G[r] @ x) for r in range(len(off)))
    return lam * x, t

if __name__ == '__main__':
    dk = {}
    for h in range(4):
        dk[h], t = design_key(h); print('head', h, 'key dir min q.k (normalized)', round(t, 4), '|dk|', round(np.linalg.norm(dk[h]), 1))
    kself = {h: kn3[h] + dk[h] for h in range(4)}
    res = {}
    for h in range(4):
        for i in range(3):
            dq, t = design_query_gather(h, i, kself[h])
            res[(h, i)] = (dq, t)
            print('gather head', h, 'pos', i, 'LP t', round(t, 4), '|dq|', None if dq is None else round(np.linalg.norm(dq), 1))
    pickle.dump(dict(dk=dk, res=res, L3=L3, pN=pN, den=den, tok11=tok11), open(ROOT + 'scripts/stageB.pkl', 'wb'))
