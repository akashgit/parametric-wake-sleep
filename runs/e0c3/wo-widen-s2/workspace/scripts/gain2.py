"""Effective code gain for head h0 in block 1: input in null(Wk_h0 diag g1) (zero-mean), output projected onto
complement of the other three heads' W_O ranges (so readout is immune to other heads)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/scripts')
from uni import *
for h in range(4):
    others = np.hstack([Wo1[:, sl(g)] for g in range(4) if g != h])
    Qo, _ = np.linalg.qr(others)
    Pc = np.eye(D) - Qo @ Qo.T
    Z = nullK(h)
    M = Pc @ Wo1[:, sl(h)] @ Wv[sl(h)] @ np.diag(g1) @ Z
    sv = np.linalg.svd(M, compute_uv=False)
    sv_noK = np.linalg.svd(Pc @ Wo1[:, sl(h)] @ Wv[sl(h)] @ np.diag(g1), compute_uv=False)
    print('head', h, 'eff gain (nullK, other-heads-free)', np.round(sv[:6], 3), ' without nullK', np.round(sv_noK[:6], 3))
    print('   principal cos W_O^h vs others:', np.round(np.linalg.svd(Pc @ np.linalg.qr(Wo1[:, sl(h)])[0], compute_uv=False)[:6], 3))
