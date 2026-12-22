"""Design u (LN0 direction at pos 3 for token '-') so that
 - gathering heads G attend positions 0,1,2 with DIGIT-INDEPENDENT (fixed) weights  (query orthogonal to key digit variation)
 - the 3x3 positional weight matrix is well conditioned (so a2,a1,a0 are linearly separable at pos 3)
 - flag head F's key attracts attention from b positions (4-6) and answer positions (7-10)
 - flag head F's own query at pos 3 attends (almost) only to itself."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
from scipy.optimize import minimize
from scipy.special import logsumexp, softmax
import pickle
g0 = sd['blocks.0.ln1.weight']; b0 = sd['blocks.0.ln1.bias']
Wq, bq, Wk, bk, Wv, bv = qkv(0)
s32 = np.sqrt(DH)
DIG = list(range(10))
def toks_at(j): return [12] if j == 7 else DIG
def sl(h): return slice(h*DH, (h+1)*DH)
Kn = {h: L0 @ Wk[sl(h)].T + bk[sl(h)] for h in range(4)}      # natural keys  [t, j, 32]
Qn = {h: L0 @ Wq[sl(h)].T + bq[sl(h)] for h in range(4)}
def qu(h, u): return (Wq[sl(h)] @ (g0 * u + b0) + bq[sl(h)]) / s32
def ku(h, u): return Wk[sl(h)] @ (g0 * u + b0) + bk[sl(h)]

F = int(sys.argv[1]) if len(sys.argv) > 1 else 3
G = [h for h in range(4) if h != F]

# flag contexts: queries at b positions and answer positions
def flag_ctx(plist):
    ctx = []
    for p in plist:
        for x in toks_at(p):
            q = Qn[F][x, p] / s32
            comp = np.array([max(q @ Kn[F][t, j] for t in toks_at(j)) for j in range(p + 1) if j != 3])
            ctx.append((q, comp))
    return ctx
CB = flag_ctx([4, 5, 6]); CA = flag_ctx([7, 8, 9, 10])

def unpack(v):
    v = v - v.mean(); return v / np.linalg.norm(v) * np.sqrt(D)

def parts(u):
    out = {}
    # digit dependence of gathering heads (logits), and positional weights
    dd = []; Wm = []
    for g in G:
        q = qu(g, u)
        s = np.array([[q @ Kn[g][d, i] for d in DIG] for i in range(3)])  # 3 x 10
        dd.append((s - s.mean(1, keepdims=True)).ravel())
        sself = q @ ku(g, u)
        w = softmax(np.concatenate([s.mean(1), [sself]]))
        Wm.append(w)
    out['dd'] = np.concatenate(dd); out['W'] = np.array(Wm)
    kF = ku(F, u)
    out['fb'] = np.array([logsumexp(np.concatenate([[0.], comp - q @ kF])) for q, comp in CB])
    out['fa'] = np.array([logsumexp(np.concatenate([[0.], comp - q @ kF])) for q, comp in CA])
    qF = qu(F, u)
    comp = np.array([max(qF @ Kn[F][t, j] for t in DIG) for j in range(3)])
    out['fself'] = logsumexp(np.concatenate([[0.], comp - qF @ kF]))
    return out

def obj(v, lam):
    u = unpack(v); P = parts(u)
    Wa = P['W'][:, :3]
    sv = np.linalg.svd(Wa, compute_uv=False)
    f = (lam['dd'] * np.mean(P['dd'] ** 2)
         + lam['flag'] * (logsumexp(P['fb'] * 4) / 4 + logsumexp(P['fa'] * 4) / 4)
         + lam['self'] * P['fself']
         - lam['cond'] * np.log(sv[-1] + 1e-6))
    return f

if __name__ == '__main__':
    lam = dict(dd=float(sys.argv[2]) if len(sys.argv) > 2 else 20.0, flag=1.0, self=1.0, cond=1.0)
    rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 0); best = None
    for trial in range(4):
        v0 = rng.normal(size=D)
        r = minimize(obj, v0, args=(lam,), method='L-BFGS-B', options={'maxiter': 3000})
        if best is None or r.fun < best[0]: best = (r.fun, r.x)
        u = unpack(r.x); P = parts(u)
        print(f'trial {trial} f={r.fun:.3f} dd_rms={np.sqrt(np.mean(P["dd"]**2)):.3f} dd_max={np.abs(P["dd"]).max():.3f} '
              f'fb_w={np.exp(-P["fb"].max()):.3f} fa_w={np.exp(-P["fa"].max()):.3f} fself_w={np.exp(-P["fself"]):.3f}', flush=True)
        print('   W (cols: pos0,pos1,pos2,self)\n', np.round(P['W'], 3), ' minsv', np.linalg.svd(P['W'][:, :3], compute_uv=False)[-1])
    pickle.dump(unpack(best[1]), open(ROOT + f'scripts/modA3_u_F{F}.pkl', 'wb'))
