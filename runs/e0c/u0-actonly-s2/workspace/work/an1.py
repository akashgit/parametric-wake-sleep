import json, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=200)
R = json.load(open('work/r1.json'))['outputs']
H = np.array([o['hidden'] for o in R]); L = np.array([o['logits'] for o in R])
h0 = H[0]
W0 = np.zeros((21, 64)); B = np.full((21, 64), np.nan)
for k in range(21):
    hp1, hp2, hn1, hn2 = H[1 + 4 * k:5 + 4 * k]
    for j in range(64):
        if hp1[j] > 0 and hp2[j] > 0:
            W0[k, j] = (hp2[j] - hp1[j]) / 100; B[k, j] = hp1[j] - 100 * W0[k, j]
        elif hn1[j] > 0 and hn2[j] > 0:
            W0[k, j] = -(hn2[j] - hn1[j]) / 100; B[k, j] = hn1[j] + 100 * W0[k, j]
b0 = np.nanmedian(B, axis=0)
print('b0', b0)
print('b0 spread', np.nanmax(np.abs(B - b0), axis=0).max())
print('relu(b0) vs h0', np.abs(np.maximum(b0, 0) - h0).max())
np.save('work/W0.npy', W0); np.save('work/b0.npy', b0)
print('op row', W0[20])
