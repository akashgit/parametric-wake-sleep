import json, sys, numpy as np
from scipy.optimize import linprog
# Fit affine model logits = W x + b by least squares on all logged probes
# (optionally weighting probes with large norm), then LP for each class.
L = [json.loads(l) for l in open("log.jsonl")]
X = np.array([l["vec"] for l in L]); Y = np.array([l["logits"] for l in L])
minnorm = float(sys.argv[1]) if len(sys.argv) > 1 else 0
mask = (np.linalg.norm(X, axis=1) >= minnorm) | (np.linalg.norm(X, axis=1) == 0)
Xa = np.hstack([X[mask], np.ones((mask.sum(), 1))])
coef, *_ = np.linalg.lstsq(Xa, Y[mask], rcond=None)
W = coef[:16].T; b = coef[16]
res = Y[mask] - Xa @ coef
print("fit rms resid", np.sqrt((res**2).mean()).round(3), "n", mask.sum())
C = 19; out = []
for c in range(C):
    # vars x(16), t ; maximize t
    A = []; ub = []
    for j in range(C):
        if j == c: continue
        A.append(np.concatenate([-(W[c] - W[j]), [1]])); ub.append(b[c] - b[j])
    r = linprog(np.r_[np.zeros(16), -1], A_ub=np.array(A), b_ub=np.array(ub),
                bounds=[(-3, 3)] * 16 + [(None, None)])
    out.append(r.x[:16].tolist()); print(c, "pred margin", round(-r.fun, 2))
json.dump(out, open("design.json", "w"))
