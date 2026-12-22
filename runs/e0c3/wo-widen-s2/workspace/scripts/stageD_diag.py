import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from stageD import *
def design(p, srcdir, prevdest, nat):
    n = D; rows = []; offs = []
    for h in range(4):
        A = Wq[sl(h)] * g1[None]; c = Wq[sl(h)] @ b1 + bq[sl(h)]
        T = TARGET[p][h]; kT = key(h, FT[T] * srcdir[T])
        comps = [key(h, FT[s] * srcdir[s]) for s in srcdir if s != T] + [key(h, prevdest[q]) for q in prevdest]
        if nat: comps += [Wk[sl(h)] @ L1nat[t, j] + bk[sl(h)] for j in range(3) for t in range(10)]
        for kc in comps:
            kd = (kT - kc) / s32; rows.append(kd @ A); offs.append(kd @ c)
    rows = np.array(rows); offs = np.array(offs)
    A_ub = np.hstack([-rows, np.ones((len(rows), 1))])
    Aeq = np.array([np.concatenate([np.ones(n), [0]])] + [np.concatenate([r, [0]]) for r in Hd * gf[None]])
    obj = np.zeros(n + 1); obj[-1] = -1
    res = linprog(obj, A_ub=A_ub, b_ub=offs, A_eq=Aeq, b_eq=np.zeros(len(Aeq)), bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    xh = zm_unit(res.x[:n]); return xh, (rows @ (R128 * xh) + offs).min()
rng = np.random.default_rng(0)
M = rng.normal(size=(D, 4)); M -= M.mean(0); Qm, _ = np.linalg.qr(M)
srcdir = {3: Qm[:, 0], 4: Qm[:, 1], 5: Qm[:, 2], 6: Qm[:, 3]}
for nat in [False, True]:
    prev = {}; out = {}
    for p in [7, 8, 9]:
        xh, m = design(p, srcdir, prev, nat); prev[p] = xh; out[p] = round(m, 2)
    print('with natural' if nat else 'designed only', out)
# single head, single pair upper bound: best possible score gap between two designed sources
for h in range(4):
    Bh = (Wq[sl(h)] * g1[None]).T @ (Wk[sl(h)] * g1[None]) / s32
    print('head', h, 'max 128*sv*sqrt2*0.75 =', round(128 * np.linalg.svd(Bh, compute_uv=False)[0] * np.sqrt(2) * 0.75, 1))
