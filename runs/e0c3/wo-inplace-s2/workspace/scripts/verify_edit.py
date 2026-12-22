"""Independent weight-algebra checks on the saved float32 edited.pt (no inputs are run)."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
import pickle
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
Ed = {k: v.double().numpy() for k, v in torch.load(WS + 'edited.pt').items()}
st = pickle.load(open(WS + 'scripts/E_v2.pkl', 'rb')); LOG = st['LOG']; nf, psi, n2 = st['nf'], st['psi'], st['n2']
eps32 = 2.0 ** -24
w0, b0 = L(0, 'ln1')
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
S = np.vstack([w0 * tc[[t for t in range(13) if t != 11]], w0 * pc, b0[None]])
d0 = Ed['blocks.0.qkv.weight'] - sd['blocks.0.qkv.weight']
print('1. block-0 qkv change applied to any addition-mode LN1 input direction: %.2e (|W| scale %.2e)' % (np.abs(d0 @ S.T).max(), np.abs(sd['blocks.0.qkv.weight']).max()))
dt = np.abs(Ed['tok.weight'] - tok).max(1)
print('2. token rows changed:', [i for i in range(13) if dt[i] > 0], ' pos changed:', np.abs(Ed['pos.weight'] - pos).max())
code = LOG['mlp0_code_units']; keep0 = [j for j in range(512) if j not in code]
for nm_, v in (('nf', nf), ('psi', psi)):
    print('3. %s: max|.out0 col (kept)| %.1e  max|.P1 col| %.1e' % (nm_, np.abs(v @ Ed['blocks.0.out.weight'][:, keep0]).max(), np.abs(v @ Ed['blocks.1.proj.weight']).max()))
print('   nf . out0 bias %.1e, nf . P1 bias %.1e, nf.n2 %.1e, nf.psi %.1e' % (nf @ Ed['blocks.0.out.bias'], nf @ Ed['blocks.1.proj.bias'], nf @ n2, nf @ psi))
for name, k in (('out0', 'blocks.0.out.weight'), ('P1', 'blocks.1.proj.weight')):
    M = sd[k] if name == 'P1' else sd[k][:, keep0]
    rem = np.linalg.norm(np.vstack([nf @ M, psi @ M]))
    print('   energy removed from %s by the two projections: %.3f%%' % (name, 100 * rem ** 2 / np.linalg.norm(M) ** 2))
# block-1 Q/K edits read only nf (bias-compensated):  dW . (w1*x_c/s + b1) + db = c * nf.x_c / s
w1, b1 = L(1, 'ln1')
dW = Ed['blocks.1.qkv.weight'] - sd['blocks.1.qkv.weight']; db = Ed['blocks.1.qkv.bias'] - sd['blocks.1.qkv.bias']
G = dW * w1                       # acts on x_c / s
coef = G @ nf
print('4. block-1 qkv edit = rank-1 in nf: residual %.1e, bias compensation residual %.1e, V rows changed %.1e' % (
    np.abs(G - np.outer(coef, nf)).max(), np.abs(dW @ b1 + db).max(), np.abs(dW[256:]).max()))
w2, b2 = L(1, 'ln2'); w20, b20 = L(0, 'ln2')
worst = max(eps32 * 4 * (np.linalg.norm(Ed['blocks.1.fc.weight'][j] * w2) * np.sqrt(128) + np.abs(Ed['blocks.1.fc.weight'][j] * b2).sum()
                         + abs(Ed['blocks.1.fc.bias'][j])) for j in LOG['mlp1_units'])
sig_m = st['xm_max'] / np.sqrt(128)
print('5. fp32 worst-case pre-activation error, new MLP1 units: %.3g  (= %.3f in units of W)' % (worst, worst * sig_m))
worst0 = max(eps32 * 4 * (np.linalg.norm(Ed['blocks.0.fc.weight'][j] * w20) * np.sqrt(128) + np.abs(Ed['blocks.0.fc.weight'][j] * b20).sum()
                          + abs(Ed['blocks.0.fc.bias'][j])) for j in code)
print('   fp32 worst-case pre-activation error, MLP0 code units: %.3g (in units of one a-digit)' % worst0)
print('6. LOG:', {k: LOG[k] for k in ('block1_att_margin', 'decode_err', 'final', 'mlp1_cost_frac', 'mlp0_code_cost_frac', 'P_0', 'max_gate')})
