"""How large a constant reference can an addition-invisible direction give at the answer positions,
if it is allowed to read the position embeddings?"""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
P0 = sd['blocks.0.proj.weight']; Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
W = [tok[t] for t in range(13) if t != 11]
for h in range(4):
    for t in range(13):
        if t == 11: continue
        for p in range(11):
            W.append(P0[:, 32*h:32*h+32] @ (Wv0[32*h:32*h+32] @ nemb(t, p) + bv0[32*h:32*h+32]))
W.append(sd['blocks.0.proj.bias'])
W = np.array(W)
U, s, Vt = np.linalg.svd(W, full_matrices=True)
r = int((s > 1e-6 * s[0]).sum())
Nn = Vt[r:].T
print('rank of non-positional addition writes', r, ' null dim', Nn.shape[1])
bias = sd['blocks.0.out.bias'] + sd['blocks.1.proj.bias'] + sd['blocks.0.proj.bias']
for p in range(7, 11):
    v = Nn.T @ (pos[p] + bias)
    print('pos', p, '|proj of pos+bias on null space| =', round(np.linalg.norm(v), 3))
C = np.array([Nn.T @ (pos[p] + bias) for p in range(7, 11)])
y = np.linalg.pinv(C) @ np.ones(4)
print('equal-reference value achievable with a unit vector:', 1 / np.linalg.norm(y))
# best common direction: maximize min_p psi.(pos_p + bias)  ~ use mean
m = np.mean([Nn.T @ (pos[p] + bias) for p in range(7, 11)], axis=0); m /= np.linalg.norm(m)
print('common direction values:', [round(float(m @ (Nn.T @ (pos[p] + bias))), 3) for p in range(7, 11)])
