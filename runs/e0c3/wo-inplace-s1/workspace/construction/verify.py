"""Weights-only audit of the candidate: algebraic checks of the '+'-run invariance claims (no forward passes)."""
import sys, pickle; sys.path.insert(0, '/tmp/w')
import numpy as np, torch
from scipy.linalg import null_space
A = torch.load('/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s1/B.pt')
Bc = torch.load(sys.argv[1] if len(sys.argv) > 1 else '/tmp/w/edited_candidate.pt')
st = pickle.load(open('/tmp/w/st_build2.pkl', 'rb'))
assert list(A.keys()) == list(Bc.keys()) and all(A[k].shape == Bc[k].shape and A[k].dtype == Bc[k].dtype for k in A)
print('keys/shapes/dtypes identical')
o = dict((k, v.double().numpy()) for k, v in A.items()); n = dict((k, v.double().numpy()) for k, v in Bc.items())
R = np.sqrt(128.); Cc = np.eye(128) - 1/128; EPS = 1e-5
def ln(x, w, b):
    xc = x - x.mean(); return xc / np.sqrt((xc**2).mean() + EPS) * w + b
T, P = o['tok.weight'], o['pos.weight']
w1, b1 = o['blocks.0.ln1.weight'], o['blocks.0.ln1.bias']; w2, b2 = o['blocks.0.ln2.weight'], o['blocks.0.ln2.bias']
w21, b21 = o['blocks.1.ln2.weight'], o['blocks.1.ln2.bias']
toks = lambda p: [10] if p == 3 else ([12] if p == 7 else range(10))
used = [(t, p) for p in range(12) for t in toks(p)]
# 1. embeddings of + tokens unchanged
print('tok rows other than "-" unchanged:', np.abs(np.delete(n['tok.weight'] - T, 11, 0)).max() == 0)
# 2. layer-0 qkv on every + token/position LN1 vector
d = max(np.abs((n['blocks.0.qkv.weight'] - o['blocks.0.qkv.weight']) @ ln(T[t] + P[p], w1, b1)).max() for t, p in used)
print('layer-0 qkv: max change of q/k/v on any +-run (token,pos): %.2e' % d)
# S0 span (all MLP0 inputs of + runs)
Wo, bo = o['blocks.0.proj.weight'], o['blocks.0.proj.bias']; Wv, bv = o['blocks.0.qkv.weight'][256:], o['blocks.0.qkv.bias'][256:]
img = [Wo[:, 32*h:32*h+32] @ (Wv[32*h:32*h+32] @ ln(T[t] + P[p], w1, b1) + bv[32*h:32*h+32]) for h in range(4) for t, p in used]
S0 = np.array([T[t] + P[p] for t, p in used] + [bo] + img)
U_, s_, _ = np.linalg.svd(Cc @ S0.T); S0c = U_[:, :(s_ > 1e-9 * s_[0]).sum()]
rep0, rep1 = st['rep0'], st['rep1']
nat0 = [i for i in range(512) if i not in rep0]; nat1 = [i for i in range(512) if i not in rep1]
# 3. natural MLP0 rows: change must read zero on every + input: (dfc*w2) in S0c-perp, centred, and dfc.b2 = 0
dfc = n['blocks.0.fc.weight'][nat0] - o['blocks.0.fc.weight'][nat0]
rt = (Cc @ (dfc * w2).T).T
print('natural MLP0 units: max |change readout on S0| %.2e, max |dfc.b2| %.2e, bias changed: %s' % (
    np.abs(rt @ S0c).max(), np.abs(dfc @ b2).max(), not np.allclose(n['blocks.0.fc.bias'][nat0], o['blocks.0.fc.bias'][nat0])))
# 4. designed MLP0 units silent: bias + R*|S0c part| + |row.b2| <= 0
fc, fb = n['blocks.0.fc.weight'][rep0], n['blocks.0.fc.bias'][rep0]
ub = R * np.linalg.norm(((Cc @ (fc * w2).T).T) @ S0c, axis=1) + fc @ b2 + fb
print('designed MLP0 units: max upper bound of pre-activation on any + input %.4f (must be < 0)' % ub.max())
# 5. beta directions: invisible in + runs at MLP1 input
betas = st['betas']; Bb = betas[7][:, None]
writers = np.hstack([n['blocks.0.out.weight'][:, nat0], n['blocks.0.out.bias'][:, None], n['blocks.1.proj.weight'], n['blocks.1.proj.bias'][:, None], S0.T])
print('beta . (every + run writer: natural MLP0 out, out bias, layer-1 proj & bias, S0): max %.2e' % np.abs(Bb.T @ writers).max())
print('beta centred %.1e, beta.(b21/w21) %.1e' % (np.abs(Bb.sum(0)).max(), np.abs(Bb.T @ (b21 / w21)).max()))
# 6. MLP1 natural rows: change proportional to sum(beta)/w21
dfc1 = n['blocks.1.fc.weight'][nat1] - o['blocks.1.fc.weight'][nat1]
bs = (Bb.sum(1)) / w21
res = dfc1 - np.outer(dfc1 @ bs / (bs @ bs), bs)
print('natural MLP1 row changes lie along sum(beta)/w21: residual %.2e' % np.abs(res).max())
# 7. tent groups: rows = (rho - s beta)/w21 per receiver -> identical on + inputs; output columns sum to zero in float32
out1 = Bc['blocks.1.out.weight'].numpy()
fc1n = n['blocks.1.fc.weight']
groups = {7: rep1[:20], 8: rep1[20:41], 9: rep1[41:52]}
for j, us in groups.items():
    rows = fc1n[us] * w21
    dif = rows - rows[0]
    off = np.abs(dif - np.outer(dif @ Bb[:, 0], Bb[:, 0])).max()
    colsum = out1[:, us].astype(np.float32).sum(1, dtype=np.float32)
    print(' receiver %d tents (%d units): rows differ only along beta (residual %.1e); float32 column sum max %.2e; max |col| %.1f' % (j, len(us), off, np.abs(colsum).max(), np.abs(out1[:, us]).max()))
# 8. what changes + runs at all
chg = [k for k in A if not torch.equal(A[k], Bc[k])]
print('changed tensors:', chg)
print('MLP0 units repurposed %d, MLP1 units repurposed %d' % (len(rep0), len(rep1)))
dW = n['blocks.1.proj.weight'] - o['blocks.1.proj.weight']
print('relative change of layer-1 proj from beta projection: %.4f ; MLP0 natural out cols: %.4f' % (
    np.linalg.norm(dW) / np.linalg.norm(o['blocks.1.proj.weight']),
    np.linalg.norm(n['blocks.0.out.weight'][:, nat0] - o['blocks.0.out.weight'][:, nat0]) / np.linalg.norm(o['blocks.0.out.weight'][:, nat0])))
