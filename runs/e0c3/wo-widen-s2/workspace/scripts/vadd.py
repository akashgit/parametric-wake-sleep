"""Subspaces seen by block 0 in addition mode (exact, from weights):
 S_add : span of LN0(tok+pos) for every (token, position) that can occur in an addition input (positions 0..10)
 V_add : span of everything that can appear in the residual at block-0 MLP input in addition mode
         = tok/pos vectors + head OV images of S_add + OV biases + proj bias (+ all-ones for LN centering)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from common import *
ADD_TP = [(d, j) for j in [0, 1, 2, 4, 5, 6, 8, 9, 10] for d in range(10)] + [(10, 3), (12, 7)]
def orth(M, tol=1e-9):
    U, s, Vt = np.linalg.svd(M, full_matrices=True)
    r = (s > tol * s[0]).sum()
    return Vt[:r].T, Vt[r:].T   # basis of row span, basis of complement
S = np.array([L0[t, j] for t, j in ADD_TP])
BS, BN = orth(S)                      # S_add basis (128 x r), null basis N (128 x 128-r)
Wq, bq, Wk, bk, Wv, bv = qkv(0)
Wo = sd['blocks.0.proj.weight']; bo = sd['blocks.0.proj.bias']
vecs = [T[t] for t in sorted(set(t for t, j in ADD_TP))] + [P[j] for j in range(11)]
for h in range(H):
    sl = slice(h*DH, (h+1)*DH)
    vecs += list((Wo[:, sl] @ Wv[sl] @ BS).T)
    vecs.append(Wo[:, sl] @ bv[sl])
vecs.append(bo); vecs.append(np.ones(D))
V = np.array(vecs)
BV, BVc = orth(V)
if __name__ == '__main__':
    print('dim S_add', BS.shape[1], 'dim N', BN.shape[1])
    print('dim V_add(+1)', BV.shape[1], 'complement', BVc.shape[1])
    np.savez(ROOT + 'scripts/subspaces.npz', BS=BS, BN=BN, BV=BV, BVc=BVc)
