"""For each block-1 head: best achievable gap (logits) between a designed source (common tag, LN fraction ft)
and every natural competitor (embedding-level approx of positions 0..2, all digits), when the dest query is designed.
Alternating LP over dest direction s_p and source tag direction s_src."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from stageD import *
def lp_box(rows, offs, extra_eq=None):
    n = D
    A_ub = np.hstack([-rows, np.ones((len(rows), 1))])
    Aeq = [np.concatenate([np.ones(n), [0]])]
    if extra_eq is not None: Aeq += [np.concatenate([r, [0]]) for r in extra_eq]
    Aeq = np.array(Aeq)
    obj = np.zeros(n + 1); obj[-1] = -1
    res = linprog(obj, A_ub=A_ub, b_ub=offs, A_eq=Aeq, b_eq=np.zeros(len(Aeq)), bounds=[(-1, 1)] * n + [(None, None)], method='highs')
    return zm_unit(res.x[:n])
def best_gap(heads, ft=0.75, iters=6, seed=0, eqd=True):
    rng = np.random.default_rng(seed)
    ssrc = zm_unit(rng.normal(size=D)); sp = zm_unit(rng.normal(size=D))
    nat = {h: [Wk[sl(h)] @ L1nat[t, j] + bk[sl(h)] for j in range(3) for t in range(10)] for h in heads}
    for it in range(iters):
        # dest step
        rows, offs = [], []
        for h in heads:
            A = Wq[sl(h)] * g1[None]; c = Wq[sl(h)] @ b1 + bq[sl(h)]
            kT = key(h, ft * ssrc)
            for kn in nat[h]:
                kd = (kT - kn) / s32; rows.append(kd @ A); offs.append(kd @ c)
        sp = lp_box(np.array(rows), np.array(offs), Hd * gf[None] if eqd else None)
        # source step
        rows, offs = [], []
        for h in heads:
            q = Wq[sl(h)] @ (g1 * R128 * sp + b1) + bq[sl(h)]
            Ak = Wk[sl(h)] * g1[None] * ft
            for kn in nat[h]:
                rows.append(q @ Ak / s32); offs.append(q @ (Wk[sl(h)] @ b1 + bk[sl(h)] - kn) / s32)
        u = lp_box(np.array(rows), np.array(offs))
        ssrc = u
        gaps = []
        for h in heads:
            q = Wq[sl(h)] @ (g1 * R128 * sp + b1) + bq[sl(h)]
            kT = key(h, ft * ssrc)
            gaps.append(min(q @ (kT - kn) / s32 for kn in nat[h]))
    return gaps, sp, ssrc
if __name__ == '__main__':
    for h in range(4):
        g, _, _ = best_gap([h]); print('head', h, 'gap vs natural', np.round(g, 2), flush=True)
    for hs in [(0, 2), (0, 1), (1, 2), (0, 3), (0, 1, 2, 3)]:
        g, _, _ = best_gap(list(hs)); print('heads', hs, 'gaps', np.round(g, 2), flush=True)
