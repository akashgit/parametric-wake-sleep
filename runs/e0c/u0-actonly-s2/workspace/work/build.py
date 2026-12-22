import numpy as np, json
W0 = np.load('work/W0.npy'); b0 = np.load('work/b0.npy'); W1 = np.load('work/W1.npy'); b1 = np.load('work/b1.npy')
Z, Y = 20, 51          # repurposed (redundant linear magnitude units)
K = 6.0                # sub logit scale -> margin K/2
beta = 3.0             # z = beta * s
gam = 44.0           # y = gam * op
Mz = 18 * beta + 1    # gate for z at op=0
nW0 = W0.copy(); nb0 = b0.copy(); nW1 = W1.copy()
add_units = [j for j in range(64) if j not in (Z, Y)]
# max pre-activation of each add unit over all add inputs (one-hot: max_a u + max_b v + b0)
maxpre = W0[:10].max(0) + W0[10:20].max(0) + b0
for j in add_units:
    nW0[20, j] = -(max(maxpre[j], 0) + 1.0)
# z unit: beta*(a + 9 - b), gated on by op
nW0[:, Z] = 0; nW0[:10, Z] = beta * np.arange(10); nW0[10:20, Z] = beta * (9 - np.arange(10))
nb0[Z] = -Mz; nW0[20, Z] = Mz
# y unit: gam*op
nW0[:, Y] = 0; nb0[Y] = 0; nW0[20, Y] = gam
c = np.arange(19.0)
nW1[Z] = K * c / beta
nW1[Y] = (-K * c ** 2 / 2 - b1) / gam
np.save('work/new.npy', np.array([0]))
np.savez('work/new.npz', W0=nW0, b0=nb0, W1=nW1, b1=b1)
# evaluate on reconstructed model
def run(op, W0_, b0_, W1_, b1_):
    A, Bd = np.meshgrid(range(10), range(10), indexing='ij'); A = A.ravel(); Bd = Bd.ravel()
    X = np.zeros((100, 21)); X[np.arange(100), A] = 1; X[np.arange(100), 10 + Bd] = 1; X[:, 20] = op
    Lg = np.maximum(X @ W0_ + b0_, 0) @ W1_ + b1_
    t = A + Bd if op == 0 else A - Bd + 9
    o = Lg.copy(); o[np.arange(100), t] = -1e9
    return (Lg.argmax(1) == t).mean(), (Lg[np.arange(100), t] - o.max(1)).min()
print('orig add', run(0, W0, b0, W1, b1))
print('new add', run(0, nW0, nb0, nW1, b1), 'new sub', run(1, nW0, nb0, nW1, b1))
dW0 = nW0 - W0; db0 = nb0 - b0; dW1 = nW1 - W1
print('delta L2', np.sqrt((dW0**2).sum() + (db0**2).sum() + (dW1**2).sum()),
      'opRow part', np.linalg.norm(dW0[20, add_units]), 'nnz', (np.abs(dW0) > 0).sum() + (np.abs(db0) > 0).sum() + (np.abs(dW1) > 0).sum())
patch = {"delta": {
    "W0": [[int(i), int(j), float(dW0[i, j])] for i, j in zip(*np.nonzero(dW0))],
    "b0": [[int(j), float(db0[j])] for j in np.nonzero(db0)[0]],
    "W1": [[int(j), int(k), float(dW1[j, k])] for j, k in zip(*np.nonzero(dW1))]}}
json.dump(patch, open('patch.json', 'w'))
