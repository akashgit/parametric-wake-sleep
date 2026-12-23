# Identifiability of the fact at on-policy "Answer:" rows (r3), within-context (leave-one-out) and cross-context
# (centroids from cloze rows / answer-only p0 rows of the same fact).
import sys, pickle, numpy as np
sys.path.insert(0, '.')
from collections import defaultdict
R3 = pickle.load(open('lk3_rows.pkl', 'rb')); X3 = np.load('lk3.npz')['X']
rows = pickle.load(open('lk_rows.pkl', 'rb')); LB = pickle.load(open('lk_labels.pkl', 'rb')); cloze = LB['cloze']
X0 = np.load('lk_L23.npz')['X'].astype(np.float32); G = np.load('lk_L23.npz')['G'].astype(np.float32)
mu = G.mean(0)
def whitener(Xs, ys):
    cent = defaultdict(list)
    for x, y in zip(Xs, ys): cent[y].append(x)
    W = np.concatenate([np.stack(v) - np.mean(v, 0) for v in cent.values()]); Cw = W.T @ W / len(W)
    Gc = G - mu; C = Cw + Gc.T @ Gc / len(G); C += 1e-2 * np.trace(C) / 1024 * np.eye(1024)
    return np.linalg.cholesky(np.linalg.inv(C))
ans = [(i, r) for i, r in enumerate(R3) if r['typ'][0] == 'ans']
fact = lambda r: (r['typ'][2], r['typ'][3])   # (rel, subj)
# cross-context: cloze centroids (teacher CoT + on-policy cz), and lat p0 centroids
cz = defaultdict(list)
for i, c in enumerate(cloze):
    if c is not None and c[2] == 0: cz[(c[0], c[1])].append(X0[i])
for i, r in enumerate(R3):
    if r['typ'][0] == 'cz': cz[(r['typ'][1], r['typ'][2])].append(X3[i])
lat = defaultdict(list)
for i, r in enumerate(rows):
    if r['kind'] == 'direct_latent' and r['typ'][3] == 0: lat[(r['typ'][1], r['typ'][2])].append(X0[i])
for i, r in enumerate(R3):
    if r['typ'][0] == 'lat' and r['typ'][1] == 'direct': lat[(r['typ'][2], r['typ'][3])].append(X3[i])
Xa = np.stack([X3[i] for i, r in ans]); fa = [fact(r) for i, r in ans]; ka = [r['typ'][1] for i, r in ans]
for name, D in (('cloze', cz), ('answer-only p0', lat)):
    keys = sorted(D); C = np.stack([np.mean(D[k], 0) for k in keys])
    L = whitener(np.concatenate([np.stack(D[k]) for k in keys]), [k for k in keys for _ in D[k]])
    d = (((Xa - mu) @ L)[:, None, :] - ((C - mu) @ L)[None]) ** 2
    pred = [keys[j] for j in d.sum(-1).argmin(1)]
    ok = [p == f for p, f, k in zip(pred, fa, ka) if k == 'direct' and f in D]
    print(f'answer-line rows classified by {name} centroids: acc {np.mean(ok):.3f} (n={len(ok)}, chance ~{1 / len(keys):.3f})')
# within-context LOO
by = defaultdict(list)
for j, f in enumerate(zip(ka, fa)): by[f].append(j)
keys = sorted(by); L = whitener(Xa, list(zip(ka, fa)))
Z = (Xa - mu) @ L; C = np.stack([Z[by[k]].mean(0) for k in keys]); n = np.array([len(by[k]) for k in keys])
ok = []
for j, f in enumerate(zip(ka, fa)):
    t = keys.index(f)
    if n[t] < 2: continue
    Cj = C.copy(); Cj[t] = (C[t] * n[t] - Z[j]) / (n[t] - 1)
    ok.append(((Cj - Z[j]) ** 2).sum(1).argmin() == t)
print(f'answer-line rows LOO within answer-line: acc {np.mean(ok):.3f} (n={len(ok)})')
