import json, numpy as np
Hs, Ls = [], []
for f in ['r1.json', 'r2.json', 'r3.json']:
    for r in json.load(open(f))['outputs']:
        Hs.append(r['hidden']); Ls.append(r['logits'])
H = np.array(Hs); L = np.array(Ls)
A = np.hstack([H, np.ones((len(H), 1))])
print('rows', len(A), 'rank', np.linalg.matrix_rank(A, tol=1e-3))
# identify existing W1,b1 (linear readout identification; consistency check on residual)
sol, res, rk, sv = np.linalg.lstsq(A, L, rcond=None)
print('max abs residual', np.abs(A @ sol - L).max(), 'min sv', sv.min())
W1 = sol[:64]; b1 = sol[64]
np.save('W1.npy', W1); np.save('b1.npy', b1)
