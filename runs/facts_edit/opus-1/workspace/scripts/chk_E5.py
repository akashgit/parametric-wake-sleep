NAME = 'E5chk'
exec(open('run_build_E5.py').read())
import numpy as np
a = np.load('lk23_E5.npz'); b = np.load('lk23_E5chk.npz')
for k in ('gate', 'up', 'down', 'rep'): print(k, 'max abs diff', float(np.abs(a[k].astype(np.float64) - b[k].astype(np.float64)).max()))
