"""Build the 4-D affine subspace from a rank-K design and sample probes in it.
python3 subspace.py raw.npy K NRAND out_prefix"""
import sys, json, numpy as np
raw = np.load(sys.argv[1]); K = int(sys.argv[2]); NR = int(sys.argv[3]); pre = sys.argv[4]
c = raw[0, :32]; U = raw[1:1 + K, :32]; al = raw[1 + K:11 + K, :K]
# orthonormalize U: U = R^T Q^T  (rows of Q^T orthonormal)
Q, R = np.linalg.qr(U.T)  # U.T = Q R  -> U = R.T Q.T
al2 = al @ R.T              # e = c + al2 @ Q.T
E = np.clip(c + al2 @ Q.T, -1.5, 1.5)
print("subspace reconstruction err", np.abs(E - (c + al2 @ Q.T)).max())
pairs = [(a, b) for a in range(10) for b in range(a, 10)]
beta = np.array([al2[a] + al2[b] for a, b in pairs])
z0 = 2 * c
rng = np.random.default_rng(42)
spread = beta.std(0)
pts = []
while len(pts) < NR:
    i = rng.integers(len(beta))
    bb = beta[i] + rng.normal(0, 0.35, K) * spread
    z = z0 + bb @ Q.T
    if np.abs(z).max() <= 3: pts.append(bb)
pts = np.array(pts)
np.savez(pre + "_sub.npz", c=c, Q=Q, al=al2, beta=beta, rand=pts)
Zd = np.clip(z0 + beta @ Q.T, -3, 3)
Zr = z0 + pts @ Q.T
json.dump(Zd.tolist(), open(pre + "_design_sums.json", "w"))
json.dump(Zr.tolist(), open(pre + "_rand.json", "w"))
print("beta spread", spread.round(2), "max|design sum|", np.abs(z0 + beta @ Q.T).max())
