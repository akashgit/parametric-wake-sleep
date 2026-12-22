import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
import modA
from modA import *
def run(use_fb, use_fa, ga_map, lam=3.0, trials=2):
    modA.GA = ga_map
    def f(u):
        parts = [gather_terms(u)] if ga_map else []
        if use_fb: parts.append(flag_terms(u, CB) / lam)
        if use_fa: parts.append(flag_terms(u, CA) / lam)
        return logsumexp(np.concatenate(parts) * 8) / 8
    cons = [{'type': 'eq', 'fun': lambda u: u.sum()}, {'type': 'ineq', 'fun': lambda u: D - u @ u}]
    rng = np.random.default_rng(2); best = None
    for t in range(trials):
        u0 = rng.normal(size=D); u0 -= u0.mean(); u0 *= 0.5 * np.sqrt(D) / np.linalg.norm(u0)
        r = minimize(f, u0, constraints=cons, method='SLSQP', options={'maxiter': 400})
        if best is None or r.fun < best[0]: best = (r.fun, r.x)
    u = best[1]
    out = {}
    if use_fb: out['fb_w'] = np.exp(-flag_terms(u, CB).max())
    if use_fa: out['fa_w'] = np.exp(-flag_terms(u, CA).max())
    if ga_map: out['leak'] = 1 - np.exp(-gather_terms(u).max())
    print(use_fb, use_fa, ga_map, {k: round(float(v), 3) for k, v in out.items()}, flush=True)
    return u
if __name__ == '__main__':
    run(False, False, {0: 0, 1: 1, 2: 2})
    run(False, False, {1: 0, 2: 1, 3: 2})
    run(True, False, {1: 0, 2: 1, 3: 2})
    run(False, True, {0: 0, 1: 1, 2: 2})
    run(True, True, {})
    run(False, False, {1: 0, 2: 1})
    run(True, True, {1: 0, 2: 1})
