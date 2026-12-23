# Nearest-centroid identification of the fact at held-out answer-line rows (r6, E5 trajectories) from r3+r5 centroids.
import sys, pickle, numpy as np
sys.path.insert(0, '.')
from collections import defaultdict
G = np.load('lk_L23.npz')['G'].astype(np.float32); mu = G.mean(0); Gc = G - mu; CG = Gc.T @ Gc / len(G)
def load(tag):
    R = pickle.load(open(f'lk{tag}_rows.pkl', 'rb')); X = np.load(f'lk{tag}.npz')['X']
    idx = [i for i, r in enumerate(R) if r['src'] == 'ans' and r['key'][2] == 0]
    return X[idx], [R[i]['typ'] for i in idx]
X3, t3 = load('3'); X5, t5 = load('5'); X6, t6 = load('6')
Xtr = np.concatenate([X3, X5]); ttr = t3 + t5
by = defaultdict(list)
for x, t in zip(Xtr, ttr): by[t].append(x)
keys = sorted(by, key=str); Cn = np.stack([np.mean(by[k], 0) for k in keys])
W = np.concatenate([np.stack(by[k]) - np.mean(by[k], 0) for k in keys]); Cw = W.T @ W / len(W)
for alpha in (0.0, 1.0, 4.0):
    C = Cw + alpha * CG; C += 1e-2 * np.trace(C) / 1024 * np.eye(1024); L = np.linalg.cholesky(np.linalg.inv(C))
    Z = (X6 - mu) @ L; Zc = (Cn - mu) @ L
    d = (Z ** 2).sum(1)[:, None] - 2 * Z @ Zc.T + (Zc ** 2).sum(1)[None]
    pred = [keys[j] for j in d.argmin(1)]
    ok = [p == t for p, t in zip(pred, t6) if t in by]
    # also: same fact (rel, subj) regardless of kind
    ok2 = [p[2:] == t[2:] for p, t in zip(pred, t6) if t in by]
    print(f'alpha {alpha}: held-out r6 answer-line NC acc {np.mean(ok):.3f} (fact match {np.mean(ok2):.3f}), n={len(ok)} of {len(t6)}; train rows {len(Xtr)}, types {len(keys)}')
# raw cosine NC (no whitening)
Z = X6 - mu; Zc = Cn - mu; Z /= np.linalg.norm(Z, axis=1, keepdims=True); Zc /= np.linalg.norm(Zc, axis=1, keepdims=True)
pred = [keys[j] for j in (Z @ Zc.T).argmax(1)]
print('cosine NC acc', np.mean([p == t for p, t in zip(pred, t6) if t in by]))
