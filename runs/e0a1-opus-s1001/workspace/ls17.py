import json, sys, numpy as np
from scipy.optimize import linprog
# Exact FD Jacobian for class 17 around its base point, LP direction, line-search probes.
L = [json.loads(l) for l in open("log.jsonl")]
X = np.array([l["vec"] for l in L]); Y = np.array([l["logits"] for l in L])
c = 17
jx = np.array(json.load(open("jac.json")))[64:80]
idx = [np.where((X == v).all(1))[0][0] for v in jx]
base = jx[0].copy(); base[0] = jx[1][0]
bi = np.where((X == base).all(1))[0][0]
y0 = Y[bi]
print("base top", np.argsort(-y0)[:4], np.sort(y0)[::-1][:4].round(3))
W = np.array([(Y[i] - y0) / (jx[k][k] - base[k]) for k, i in enumerate(idx)]).T
A, ub = [], []
for j in range(19):
    if j == c: continue
    A.append(np.r_[-(W[c] - W[j]), 1]); ub.append(y0[c] - y0[j])
R = float(sys.argv[1])
bnds = [(max(-3, base[k] - R) - base[k], min(3, base[k] + R) - base[k]) for k in range(16)] + [(None, None)]
r = linprog(np.r_[np.zeros(16), -1], A_ub=np.array(A), b_ub=np.array(ub), bounds=bnds)
d = r.x[:16]; print("pred", round(-r.fun, 3), d.round(2))
json.dump([np.clip(base + s * d, -3, 3).tolist() for s in [0.4, 0.7, 1.0]], open("ls17.json", "w"))
