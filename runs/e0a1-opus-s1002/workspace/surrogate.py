import json, numpy as np, sys, glob
# Fit offline surrogate logits = U tanh(W x + b) + c to all probe data (no queries).
X = []; Y = []
L = json.load(open('r1_logits.json')); V1 = json.load(open('p1.json'))
X += V1; Y += L
for fn in sorted(glob.glob('r[0-9]*.json')):
    if fn == 'r1_logits.json': continue
    d = json.load(open(fn)); X += d['vecs']; Y += [o['logits'] for o in d['out']]
X = np.array(X); Y = np.array(Y); N = len(X)
print('N', N)
H = int(sys.argv[1]) if len(sys.argv) > 1 else 32
act = sys.argv[2] if len(sys.argv) > 2 else 'tanh'
rng = np.random.default_rng(0)
perm = rng.permutation(N); te = perm[:N // 6]; tr = perm[N // 6:]
def fit(idx, iters=6000, wd=1e-4):
    W = rng.normal(0, 0.3, (16, H)); b = np.zeros(H); U = rng.normal(0, 0.3, (H, 19)); c = Y.mean(0).copy()
    ps = [W, b, U, c]; m = [np.zeros_like(p) for p in ps]; v = [np.zeros_like(p) for p in ps]
    Xi, Yi = X[idx], Y[idx]
    for t in range(1, iters + 1):
        Z = Xi @ W + b
        A = np.tanh(Z) if act == 'tanh' else np.maximum(Z, 0)
        P = A @ U + c; E = (P - Yi) / len(Xi)
        gU = A.T @ E + wd * U; gc = E.sum(0)
        dA = E @ U.T
        dZ = dA * (1 - A ** 2) if act == 'tanh' else dA * (Z > 0)
        gW = Xi.T @ dZ + wd * W; gb = dZ.sum(0)
        for i, g in enumerate([gW, gb, gU, gc]):
            m[i] = 0.9 * m[i] + 0.1 * g; v[i] = 0.999 * v[i] + 0.001 * g * g
            ps[i] -= 0.01 * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return ps
def pred(ps, Xq):
    W, b, U, c = ps; Z = Xq @ W + b
    return (np.tanh(Z) if act == 'tanh' else np.maximum(Z, 0)) @ U + c
ps = fit(tr)
for name, idx in [('train', tr), ('test', te)]:
    P = pred(ps, X[idx]); r = np.sqrt(((P - Y[idx]) ** 2).mean())
    print(name, 'rmse', round(r, 3), 'argmax agree', np.mean(P.argmax(1) == Y[idx].argmax(1)))
print('Y std', Y.std())
ps = fit(np.arange(N))
np.save('surr_%s_%d.npy' % (act, H), np.array(ps, dtype=object), allow_pickle=True)
