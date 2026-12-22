"""LP: choose base c and step d so that linear model f0 + J(2c + s d) has argmax s with max margin.
usage: python3 design.py BOX SUMBOX(0/1) out.json"""
import sys, json, numpy as np
from scipy.optimize import linprog
J = np.load("J.npy"); f0 = np.load("f0.npy")
if len(sys.argv) > 4:
    J = np.load(sys.argv[4]); f0 = np.load(sys.argv[5])
box = float(sys.argv[1]); sumbox = int(sys.argv[2])
n, D = J.shape  # 19, 32
# vars: c (32), d (32), m
nv = 2 * D + 1
A, b = [], []
for s in range(n):
    for k in range(n):
        if k == s: continue
        # m - [(f0_s-f0_k) + (J_s-J_k).(2c + s d)] <= 0
        row = np.zeros(nv)
        row[:D] = -2 * (J[s] - J[k]); row[D:2*D] = -s * (J[s] - J[k]); row[-1] = 1
        A.append(row); b.append(f0[s] - f0[k])
def boxrow(cc, dd):
    for sign in (1, -1):
        for j in range(D):
            row = np.zeros(nv); row[j] = sign * cc; row[D + j] = sign * dd
            A.append(row); b.append(box)
for i in range(10):
    boxrow(1, i)
if sumbox:
    for s in range(19):
        boxrow(2, s)
cost = np.zeros(nv); cost[-1] = -1
res = linprog(cost, A_ub=np.array(A), b_ub=np.array(b), bounds=[(None, None)] * nv)
c = res.x[:D]; d = res.x[D:2*D]
print("status", res.status, res.message); print("margin", -res.fun)
emb = [(c + i * d).tolist() for i in range(10)]
json.dump({"embed": emb}, open(sys.argv[3], "w"))
sums = [(2 * c + s * d).tolist() for s in range(19)]
json.dump(sums, open(sys.argv[3].replace(".json", "_sums.json"), "w"))
pred = f0 + J @ np.array(sums).T
print("pred argmax", pred.argmax(0))
print("max|emb|", np.abs(emb).max(), "max|sum|", np.abs(sums).max())
