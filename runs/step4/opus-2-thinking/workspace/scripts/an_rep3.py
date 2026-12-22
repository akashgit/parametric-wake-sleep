import json, numpy as np
d = np.load('read_r2.npz'); lens = d['lens']
info = json.load(open('read2_info.json'))
off = np.concatenate([[0], np.cumsum(lens)])
r2 = np.load('rep_dir.npy')
fin = np.zeros(off[-1], bool)
for k, inf in enumerate(info):
    if inf['kind'] == 'fin': fin[off[k]:off[k+1]] = True
for L in [11, 13, 15, 17, 19, 21, 23]:
    X = d[f'L{L}'].astype(np.float32)
    s = X @ r2; nrm = np.linalg.norm(X, axis=1)
    print(f"L{L}: clean proj mean={s[fin].mean():.3f} rms={np.sqrt((s[fin]**2).mean()):.3f}  energy frac={np.mean((s[fin]/nrm[fin])**2):.4f}  loop-text proj mean={s[~fin].mean():.3f}")
