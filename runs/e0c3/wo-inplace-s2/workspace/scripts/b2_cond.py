import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
N = np.load('/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts/null_dirs.npy')
P0 = sd['blocks.0.proj.weight']
Pinv = np.linalg.inv(P0)
G = N.T @ Pinv.T @ Pinv @ N  # |P0^{-1} v|^2 for v in N
ev, evec = np.linalg.eigh(G)
print('|P0^-1 v| over unit v in N: min', np.sqrt(ev[0]), 'max', np.sqrt(ev[-1]))
print('all', np.sqrt(ev))
U, s, Vt = np.linalg.svd(P0)
print('P0 singular values', s[:5], s[-5:])
