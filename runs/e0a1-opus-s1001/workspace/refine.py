import json, sys, numpy as np
from scipy.optimize import linprog
# usage: refine.py width radius target_margin
# For each class, best-so-far vector; if its margin < target, fit kernel-weighted
# affine model around it and take LP step within box radius. Writes refine.json + refine_cls.json
width, radius, target = map(float, sys.argv[1:4])
L = [json.loads(l) for l in open("log.jsonl")]
X = np.array([l["vec"] for l in L]); Y = np.array([l["logits"] for l in L])
C = 19
def marg(y, c): o = np.delete(y, c); return y[c] - o.max()
best = {}
for c in range(C):
    m = np.array([marg(y, c) for y in Y]); i = m.argmax(); best[c] = (m[i], X[i])
out, cls = [], []
for c in range(C):
    m0, x0 = best[c]
    print(c, "best", round(m0, 3), end=" ")
    if m0 >= target: print("ok"); continue
    d = np.linalg.norm(X - x0, axis=1); w = np.exp(-(d / width) ** 2)
    Xa = np.hstack([X - x0, np.ones((len(X), 1))]) * np.sqrt(w)[:, None]
    coef, *_ = np.linalg.lstsq(Xa, Y * np.sqrt(w)[:, None], rcond=1e-3)
    W = coef[:16].T; b = coef[16]
    A, ub = [], []
    for j in range(C):
        if j == c: continue
        A.append(np.r_[-(W[c] - W[j]), 1]); ub.append(b[c] - b[j])
    bnds = [(max(-3, x0[k] - radius) - x0[k], min(3, x0[k] + radius) - x0[k]) for k in range(16)] + [(None, None)]
    r = linprog(np.r_[np.zeros(16), -1], A_ub=np.array(A), b_ub=np.array(ub), bounds=bnds)
    print("pred", round(-r.fun, 3), "effN", round(w.sum(), 1))
    out.append((x0 + r.x[:16]).tolist()); cls.append(c)
json.dump(out, open("refine.json", "w")); json.dump(cls, open("refine_cls.json", "w"))
