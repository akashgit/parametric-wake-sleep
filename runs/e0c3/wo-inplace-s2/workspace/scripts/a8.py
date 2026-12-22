import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
Wq, bq, Wk, bk, Wv, bv = qkv(0)
P0 = sd['blocks.0.proj.weight']; pb0 = sd['blocks.0.proj.bias']
plus_toks = [0,1,2,3,4,5,6,7,8,9,10,12]
vecs = [tok[t] for t in plus_toks] + [pos[p] for p in range(11)] + [pb0]
for h in range(4):
    s = slice(32*h, 32*h+32)
    for t in plus_toks:
        for p in range(11):
            vecs.append(P0[:, s] @ (Wv[s] @ nemb(t, p) + bv[s]))
V = np.array(vecs)
A = np.vstack([V, np.ones((1, 128))])
U, sv, Vt = np.linalg.svd(A)
print('singular values tail', sv[-8:] / sv[0])
rank = np.sum(sv > 1e-9 * sv[0]); print('rank', rank)
N = Vt[rank:].T  # null space basis, exactly orthogonal to all + writes before MLP0 and to ones
print('null dim', N.shape[1], 'max |V N|', np.abs(V @ N).max(), '|1.N|', np.abs(N.sum(0)).max())
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']
print('|N^T out0| per dir', np.linalg.norm(N.T @ out0, axis=1), ' |N^T P1|', np.linalg.norm(N.T @ P1, axis=1))
np.save('/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts/null_dirs.npy', N)
