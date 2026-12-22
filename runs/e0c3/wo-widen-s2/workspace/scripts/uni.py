"""Feasibility of block-1 'uniform known-weight' routing through one head h0.
All designed positions j (3..10) have LN1 direction N_j = ft*t + r_j with r_j in null(Wk_h0 diag g1) (zero mean),
so h0 keys of designed positions are identical -> exactly uniform weights over designed sources.
Query at dest p: N_p = ft*t + r_p.  Want gap vs natural keys (embedding approx) large.
Reports: gap, robust gap (natural LN1 perturbation of norm EPS*sqrt(128)), value gain for codes."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from stageD import *
from scipy.linalg import null_space
Wo1 = sd['blocks.1.proj.weight']
ONE = np.ones(D) / np.sqrt(D)
def nullK(h):
    A = np.vstack([Wk[sl(h)] * g1[None], ONE[None]])
    return null_space(A)            # (128, ~95)
def lp(rows, offs, nvar, box=1.0):
    A_ub = np.hstack([-rows, np.ones((len(rows), 1))])
    obj = np.zeros(nvar + 1); obj[-1] = -1
    r = linprog(obj, A_ub=A_ub, b_ub=offs, bounds=[(-box, box)] * nvar + [(None, None)], method='highs')
    return r.x[:nvar]
def run(h, ft, iters=8, seed=0):
    rng = np.random.default_rng(seed)
    Z = nullK(h); Y = null_space(ONE[None])
    t = zm_unit(rng.normal(size=D)); r = Z @ rng.normal(size=Z.shape[1]); r *= np.sqrt(1 - ft**2) / np.linalg.norm(r)
    nat = [Wk[sl(h)] @ L1nat[tt, j] + bk[sl(h)] for j in range(3) for tt in range(10)]
    A = Wq[sl(h)] * g1[None] * R128; c = Wq[sl(h)] @ b1 + bq[sl(h)]
    for it in range(iters):
        kT = key(h, ft * t)
        # r step (in null-K coords)
        rows, offs = [], []
        q0 = A @ (ft * t) + c
        for kn in nat:
            kd = (kT - kn) / s32; rows.append(kd @ A @ Z); offs.append(kd @ q0)
        y = lp(np.array(rows), np.array(offs), Z.shape[1]); r = Z @ y; r *= np.sqrt(1 - ft**2) / np.linalg.norm(r)
        # t step: q fixed (using current t), key linear in t
        q = A @ (ft * t + r) + c
        rows, offs = [], []
        Ak = Wk[sl(h)] * g1[None] * R128 * ft
        for kn in nat:
            rows.append(q @ Ak @ Y / s32); offs.append(q @ (Wk[sl(h)] @ b1 + bk[sl(h)] - kn) / s32)
        t = zm_unit(Y @ lp(np.array(rows), np.array(offs), Y.shape[1]))
    q = A @ (ft * t + r) + c; kT = key(h, ft * t)
    gaps = np.array([q @ (kT - kn) / s32 for kn in nat])
    rob = np.linalg.norm(Wk[sl(h)].T @ q) / s32     # logits per unit LN1-perturbation norm
    return gaps.min(), rob, t, r, q
if __name__ == '__main__':
    for h in [0, 2, 3]:
        for ft in [0.5, 0.65, 0.8]:
            g, rob, t, r, q = run(h, ft)
            # value gain: top singular values of Wo_h Wv_h diag(g1) restricted to null-K
            Z = nullK(h)
            M = Wo1[:, sl(h)] @ Wv[sl(h)] @ np.diag(g1) @ Z
            sv = np.linalg.svd(M, compute_uv=False)
            print(f'h{h} ft{ft}: gap {g:.2f}  logits/unit-LN1-pert {rob:.2f}  OV(nullK) sv {np.round(sv[:8],2)}', flush=True)
