import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from design0 import *
from scipy.optimize import minimize
from scipy.special import logsumexp

def contexts(hF, plist):
    """For each query context (x,p): list of (a, c) with s3 - s_j = a.u + c (per competitor source token set)
    Return arrays per context: A (nsrc,128), C (nsrc,) where competitors j are taken worst-case over tokens"""
    sl = slice(hF*DH, (hF+1)*DH)
    Ak = Wk[sl] * g0[None]; ck = Wk[sl] @ b0 + bk[sl]
    ctx = []
    for p in plist:
        for x in toks_at(p):
            q = hq(hF, L0[x, p]) / s32
            a = q @ Ak; c0 = q @ ck
            comp = []
            for j in range(p + 1):
                if j == 3: continue
                comp.append(max(q @ hk(hF, L0[t, j]) for t in toks_at(j)))
            ctx.append((a, c0, np.array(comp)))
    return ctx

def neg_logw(u, ctx):
    # -log w3 lower bound: log(1 + sum_j exp(s_j - s3)) ; s3 = a.u + c0
    vals = []
    for a, c0, comp in ctx:
        s3 = a @ u + c0
        vals.append(logsumexp(np.concatenate([[0.0], comp - s3])))
    return np.array(vals)

def opt(ctx, iters=3):
    n = D
    cons = [{'type': 'eq', 'fun': lambda u: u.sum()},
            {'type': 'ineq', 'fun': lambda u: D - u @ u}]
    best = None
    rng = np.random.default_rng(0)
    for trial in range(iters):
        u0 = rng.normal(size=n); u0 -= u0.mean(); u0 *= np.sqrt(D) / np.linalg.norm(u0) * 0.5
        # minimize soft-max over contexts of -log w (smooth with temperature)
        f = lambda u: logsumexp(neg_logw(u, ctx) * 5) / 5
        r = minimize(f, u0, constraints=cons, method='SLSQP', options={'maxiter': 300})
        v = neg_logw(r.x, ctx).max()
        if best is None or v < best[0]: best = (v, r.x)
    return best

if __name__ == '__main__':
    for hF in range(4):
        for plist in [[4, 5, 6], [7, 8, 9, 10], list(range(4, 11))]:
            v, u = opt(contexts(hF, plist), iters=2)
            print('head', hF, plist, 'min w3 >=', round(float(np.exp(-v)), 3), flush=True)
