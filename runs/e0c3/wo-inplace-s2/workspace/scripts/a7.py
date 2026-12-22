import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
w0, b0 = L(0, 'ln1')
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
plus_toks = [0,1,2,3,4,5,6,7,8,9,10,12]
S = np.vstack([w0 * tc[plus_toks], w0 * pc, b0[None]])  # span of LN1 outputs in + mode (25)
Wq, bq, Wk, bk, Wv, bv = qkv(0)
P0 = sd['blocks.0.proj.weight']; pb0 = sd['blocks.0.proj.bias']
# attention output = P0 @ (sum_h attn-weighted values); values = Wv @ s + bv, s in span S (affine: weights sum to 1)
Vspan = (Wv @ S.T).T  # 25 x 128 (value-space vectors)  plus bv
writes = [tok[plus_toks], pos, (P0 @ (Wv @ S.T)).T, (P0 @ bv)[None], pb0[None], np.ones((1, 128))]
# careful: per-head mixing: attention mixes per head separately, so span is sum over heads of P0_h Wv_h S
per_head = []
for h in range(4):
    s = slice(32*h, 32*h+32)
    per_head.append((P0[:, s] @ (Wv[s] @ S.T)).T)
    per_head.append((P0[:, s] @ bv[s])[None])
Wr = np.vstack([tok[plus_toks], pos] + per_head + [pb0[None], np.ones((1, 128))])
U, sv, Vt = np.linalg.svd(Wr, full_matrices=True)
print('rank of + mode post-attn0 residual span (incl ones):', np.sum(sv > 1e-8 * sv[0]), 'of', Wr.shape)
print('smallest singular values', sv[-8:])
