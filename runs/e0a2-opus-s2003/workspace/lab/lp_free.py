"""LP over free embeddings under the linear model f0 + J z.  python3 lp_free.py BOUND out
optional: J.npy/f0.npy override via argv[3], argv[4]"""
import sys, json, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
bound = float(sys.argv[1]); out = sys.argv[2]
J = np.load(sys.argv[3] if len(sys.argv) > 3 else "J.npy"); f0 = np.load(sys.argv[4] if len(sys.argv) > 4 else "f0.npy")
n, D = J.shape
pairs = [(a, b) for a in range(10) for b in range(a, 10)]
nv = 10 * D + 1
rows, b = [], []
A = lil_matrix((len(pairs) * (n - 1), nv)); r = 0
for (a, bb) in pairs:
    s = a + bb
    for k in range(n):
        if k == s: continue
        g = -(J[s] - J[k])
        A[r, a * D:(a + 1) * D] = A[r, a * D:(a + 1) * D].toarray() + g
        A[r, bb * D:(bb + 1) * D] = A[r, bb * D:(bb + 1) * D].toarray() + g
        A[r, -1] = 1
        b.append(f0[s] - f0[k]); r += 1
cost = np.zeros(nv); cost[-1] = -1
res = linprog(cost, A_ub=A.tocsr(), b_ub=np.array(b), bounds=[(-bound, bound)] * (10 * D) + [(None, None)])
print(res.status, "margin", -res.fun)
E = res.x[:-1].reshape(10, D)
json.dump({"embed": E.tolist()}, open(out + ".json", "w"))
json.dump([(E[a] + E[bb]).tolist() for a, bb in pairs], open(out + "_sums.json", "w"))
Z = np.array([E[a] + E[bb] for a, bb in pairs])
print("max |sum|", np.abs(Z).max(), "mean norm of sums", np.linalg.norm(Z, axis=1).mean())
