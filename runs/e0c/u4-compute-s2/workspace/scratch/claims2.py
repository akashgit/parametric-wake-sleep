import numpy as np
d = np.load('B.npz'); W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
P = W0[:10, None, :] + W0[None, 10:20, :] + b0
S = np.add.outer(np.arange(10), np.arange(10))
for k in [58, 31, 30, 9, 29, 43, 36, 46, 19, 51, 42, 26, 0, 20]:
    for thr in [0.0, 0.1]:
        frac = [int((P[:, :, k][S == s] > thr).sum()) for s in range(19)]
        tot = [int((S == s).sum()) for s in range(19)]
        print(k, 'thr', thr, ' '.join(f'{f}/{t}' for f, t in zip(frac, tot)))
