import json, numpy as np
d = np.load('read_r2.npz'); lens = d['lens']
D = np.load('rep_dirs.npz')
info = json.load(open('read2_info.json'))
off = np.concatenate([[0], np.cumsum(lens)])
fin_mask = np.zeros(off[-1], bool)
for k, inf in enumerate(info):
    if inf['kind'] == 'fin': fin_mask[off[k]:off[k+1]] = True
for L in [11, 13, 15, 17, 19, 21, 23]:
    X = d[f'L{L}'].astype(np.float32)
    u = D[f'L{L}'] / np.linalg.norm(D[f'L{L}'])
    s = X @ u
    nrm = np.linalg.norm(X, axis=1)
    print(f"L{L}: all-token proj on finished texts mean={s[fin_mask].mean():.2f} std={s[fin_mask].std():.2f} |x| mean={nrm[fin_mask].mean():.2f}; frac of energy along u={np.mean((s[fin_mask]/nrm[fin_mask])**2):.4f}  |diff|={np.linalg.norm(D[f'L{L}']):.2f}")
