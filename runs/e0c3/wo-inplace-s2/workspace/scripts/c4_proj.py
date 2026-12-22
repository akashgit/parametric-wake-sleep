import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
N = np.load(WS + 'scripts/null_dirs.npy')
P0 = sd['blocks.0.proj.weight']; Pinv = np.linalg.inv(P0)
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']
ev, evec = np.linalg.eigh(N.T @ Pinv.T @ Pinv @ N); n2 = N @ evec[:, 0]; Nr = N @ evec[:, 1:]
e2, v2 = np.linalg.eigh(Nr.T @ (out0 @ out0.T + P1 @ P1.T) @ Nr + 1e-3 * Nr.T @ Pinv.T @ Pinv @ Nr)
nf = Nr @ v2[:, 0]; Nr2 = Nr @ v2[:, 1:]
bs = sd['blocks.0.out.bias'] + sd['blocks.1.proj.bias']
psi = Nr2 @ (Nr2.T @ bs); P_0 = np.linalg.norm(psi); psi /= P_0
for nm_, v in (('nf', nf), ('psi', psi), ('n2', n2)):
    print(nm_, '|v.out0| =', round(np.linalg.norm(v @ out0), 4), ' |v.P1| =', round(np.linalg.norm(v @ P1), 4))
# energy of every null direction
EN = Nr.T @ (out0 @ out0.T + P1 @ P1.T) @ Nr
print('eigen-energies in Nr (sqrt):', np.round(np.sqrt(np.linalg.eigvalsh(EN)), 3))
print('random unit direction typical |v.out0|, |v.P1|:', round(np.linalg.norm(out0) / np.sqrt(128), 3), round(np.linalg.norm(P1) / np.sqrt(128), 3))
print('P_0 =', P_0, ' |bias_sum| =', np.linalg.norm(bs), ' |N^T bias_sum| =', np.linalg.norm(N.T @ bs))
