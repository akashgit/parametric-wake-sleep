import json, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=220)
W0 = np.load('work/W0.npy'); b0 = np.load('work/b0.npy')
X = np.array(json.load(open('work/p2.json')))
H = []; L = []
for f in ['r1', 'r2']:
    R = json.load(open(f'work/{f}.json'))['outputs']
    H += [o['hidden'] for o in R]; L += [o['logits'] for o in R]
H = np.array(H); L = np.array(L)
Hp = np.maximum(X @ W0 + b0, 0)
print('W0 check err', np.abs(Hp - H[85:]).max())
A = np.hstack([H, np.ones((len(H), 1))])
print('rank', np.linalg.matrix_rank(A, tol=1e-6), 'never active units', np.where(H.max(0) == 0)[0])
# identification of existing readout weights (linear system)
sol = np.linalg.lstsq(A, L, rcond=None)[0]
print('resid', np.abs(A @ sol - L).max())
W1 = sol[:64]; b1 = sol[64]
np.save('work/W1.npy', W1); np.save('work/b1.npy', b1)
