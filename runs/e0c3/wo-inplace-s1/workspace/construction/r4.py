"""4-head layer-1 routing design: receivers share direction r; head h attends source beacon z_h.
Relative score of key direction z (unit, centred) for head h from receiver direction r: 2*d_h(r).z (bias parts
of the key are query-only constants and cancel in softmax)."""
import sys, pickle; sys.path.insert(0, '/tmp/w')
import numpy as np, torch
np.set_printoptions(precision=3, suppress=True, linewidth=200)
SRC = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s1/B.pt'
sd = dict((k, v.double().numpy()) for k, v in torch.load(SRC).items())
R = np.sqrt(128.); Cc = np.eye(128) - 1/128
wl, bl = sd['blocks.1.ln1.weight'], sd['blocks.1.ln1.bias']
W1 = sd['blocks.1.qkv.weight']; B1 = sd['blocks.1.qkv.bias']
Wq1, Wk1, Wv1 = W1[:128], W1[128:256], W1[256:]; bq1 = B1[:128]
hs = lambda h: slice(32*h, 32*h+32)
def unit(v): v = Cc @ v; return v / np.linalg.norm(v)
def det(h, r):
    q = Wq1[hs(h)] @ (R * wl * r + bl) + bq1[hs(h)]
    return Cc @ (wl * (Wk1[hs(h)].T @ q)) / np.sqrt(32) * R
def design(r, lam=0.3):
    D = [det(h, r) for h in range(4)]
    Z = []
    for h in range(4):
        others = np.array([D[k] for k in range(4) if k != h]).T
        Q = np.linalg.qr(others)[0]
        p = D[h] - Q @ (Q.T @ D[h])
        z = unit(p / np.linalg.norm(p) - lam * sum(D[k] / np.linalg.norm(D[k]) for k in range(4) if k != h))
        Z.append(z)
    S = np.array([[D[h] @ Z[k] for k in range(4)] + [D[h] @ r] for h in range(4)])  # row h: scores to z_0..z_3, self
    marg = [S[h, h] - max(np.delete(S[h], h)) for h in range(4)]
    return min(marg), S, Z, D
if __name__ == '__main__':
    rng = np.random.default_rng(0)
    best = None
    for trial in range(40):
        r = unit(rng.normal(size=128))
        cur = design(r)[0]
        step = 0.3
        for it in range(1500):
            r2 = unit(r + step * rng.normal(size=128) / np.sqrt(128))
            v = design(r2)[0]
            if v > cur: r, cur = r2, v
            if it % 500 == 499: step *= 0.5
        if best is None or cur > best[0]: best = (cur, r)
        print(trial, round(cur, 2), round(best[0], 2), flush=True)
    m, S, Z, D = design(best[1])
    print('margin', m); print(S)
    pickle.dump(dict(r=best[1], Z=Z), open('/tmp/w/st_r4.pkl', 'wb'))
