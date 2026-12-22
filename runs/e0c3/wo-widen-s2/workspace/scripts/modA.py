"""Module A: choose u = normalized LN0 input direction at pos 3 (sub mode, token '-').
Heads (block 0): gathering at pos3: head GA[i] attends position i (a2@0, a1@1, a0@2).
flag: head FB key attracts queries at b positions 4..6 ; head FA key attracts queries at answer positions 7..10.
All scores from embedding-level vectors L0[t,j] = LN0(tok[t]+pos[j]) and l3 = g0*u+b0."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from design0 import *
from scipy.optimize import minimize
from scipy.special import logsumexp
import pickle

GA = {0: 0, 1: 1, 2: 2}   # head -> target position at pos 3   (head h gathers position GA[h])
FB, FA = 0, 3

def aff_q(h): sl = slice(h*DH, (h+1)*DH); return Wq[sl] * g0[None] / s32, (Wq[sl] @ b0 + bq[sl]) / s32
def aff_k(h): sl = slice(h*DH, (h+1)*DH); return Wk[sl] * g0[None], Wk[sl] @ b0 + bk[sl]

def flag_ctx(h, plist):
    Ak, ck = aff_k(h); ctx = []
    for p in plist:
        for x in toks_at(p):
            q = hq(h, L0[x, p]) / s32
            comp = [max(q @ hk(h, L0[t, j]) for t in toks_at(j)) for j in range(p + 1) if j != 3]
            ctx.append((q @ Ak, q @ ck, np.array(comp)))
    return ctx

def gather_terms(u):
    out = []
    for h, i in GA.items():
        Aq, cq = aff_q(h); Ak, ck = aff_k(h)
        q = Aq @ u + cq
        kself = Ak @ u + ck
        for d in DIG:
            st = q @ hk(h, L0[d, i])
            comp = [max(q @ hk(h, L0[t, j]) for t in DIG) for j in range(3) if j != i]
            comp.append(q @ kself)
            out.append(logsumexp(np.concatenate([[0.0], np.array(comp) - st])))
    return np.array(out)  # = -log(weight on target) upper bound

CB = flag_ctx(FB, [4, 5, 6]); CA = flag_ctx(FA, [7, 8, 9, 10])
def flag_terms(u, ctx):
    return np.array([logsumexp(np.concatenate([[0.0], comp - (a @ u + c)])) for a, c, comp in ctx])

def report(u):
    fb = flag_terms(u, CB); fa = flag_terms(u, CA); ga = gather_terms(u)
    print('flag_b min w', np.exp(-fb.max()), 'flag_a min w', np.exp(-fa.max()), 'gather max leak', 1 - np.exp(-ga.max()))
    return fb, fa, ga

if __name__ == '__main__':
    lam = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    def f(u):
        fb = flag_terms(u, CB); fa = flag_terms(u, CA); ga = gather_terms(u)
        # want flags w >= ~0.3 (term <= 1.2), gathering leak small (term -> 0)
        allt = np.concatenate([fb / lam, fa / lam, ga])
        return logsumexp(allt * 8) / 8
    cons = [{'type': 'eq', 'fun': lambda u: u.sum()},
            {'type': 'ineq', 'fun': lambda u: D - u @ u}]
    rng = np.random.default_rng(1); best = None
    for trial in range(3):
        u0 = rng.normal(size=D); u0 -= u0.mean(); u0 *= 0.5 * np.sqrt(D) / np.linalg.norm(u0)
        r = minimize(f, u0, constraints=cons, method='SLSQP', options={'maxiter': 500})
        print('trial', trial, r.fun, np.linalg.norm(r.x))
        report(r.x)
        if best is None or r.fun < best[0]: best = (r.fun, r.x)
    pickle.dump(best[1], open(ROOT + f'scripts/modA_u.pkl', 'wb'))
