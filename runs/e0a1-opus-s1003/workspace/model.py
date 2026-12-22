import json, numpy as np, sys
# Fit affine surrogate (optionally weighted toward points near anchor), then per class
# maximize the surrogate margin within an L_inf trust region around the best-known vector.
L = [json.loads(l) for l in open('log.jsonl')]
X = np.array([d['vec'] for d in L]); Y = np.array([d['logits'] for d in L])

def margin(lg, c):
    o = np.delete(lg, c); return lg[c] - o.max()

def fit(anchor=None, bw=None):
    Xa = np.hstack([X, np.ones((len(X), 1))])
    w = np.ones(len(X)) if anchor is None else np.exp(-np.sum((X - anchor) ** 2, 1) / (2 * bw ** 2)) + 1e-3
    W = np.sqrt(w)[:, None]
    Wt, *_ = np.linalg.lstsq(Xa * W, Y * W, rcond=1e-6)
    return Wt[:-1].T, Wt[-1]  # A (19x16), b

def best_point(c):
    ms = [margin(y, c) for y in Y]; i = int(np.argmax(ms)); return X[i], ms[i]

def optimize(A, b, c, x0, delta, iters=3000):
    # projected subgradient ascent on smooth-max margin
    x = x0.copy()
    for t in range(iters):
        lg = A @ x + b; o = [k for k in range(19) if k != c]
        z = lg[o] * 8; p = np.exp(z - z.max()); p /= p.sum()
        g = A[c] - p @ A[o]
        x = x + 0.01 * g
        x = np.clip(x, x0 - delta, x0 + delta); x = np.clip(x, -3, 3)
    return x

if __name__ == '__main__':
    classes = json.loads(sys.argv[1]); delta = float(sys.argv[2]); bw = float(sys.argv[3]); out = sys.argv[4]
    res = []
    A0, b0 = fit()
    pred = (X @ A0.T + b0); print('global affine resid rms %.3f, logit std %.3f' % (np.sqrt(((pred - Y) ** 2).mean()), Y.std()))
    for c in classes:
        x0, m0 = best_point(c)
        A, b = fit(x0, bw)
        x = optimize(A, b, c, x0, delta)
        print(c, 'cur best %.3f' % m0, 'surrogate at x0 %.3f -> new %.3f' % (margin(A @ x0 + b, c), margin(A @ x + b, c)))
        res.append([float(v) for v in x.round(3)])
    json.dump(res, open(out, 'w'))
