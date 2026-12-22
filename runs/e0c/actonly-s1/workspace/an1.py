import json, numpy as np
X = np.array(json.load(open('p1.json')))
R = json.load(open('r1.json'))['outputs']
H = np.array([r['hidden'] for r in R]); L = np.array([r['logits'] for r in R])
W0 = np.full((21, 64), np.nan); b0 = np.full(64, np.nan)
for blk in range(2):
    x0 = X[blk*22]; h0 = H[blk*22]
    Hp = H[blk*22+1: blk*22+22]
    act = (h0 > 0.05) & np.all(Hp > 0.05, axis=0)
    G = (Hp - h0) / 0.5
    for j in np.where(act)[0]:
        W0[:, j] = G[:, j]
        b0[j] = h0[j] - x0 @ G[:, j]
print('units recovered', np.sum(~np.isnan(b0)), 'missing', np.where(np.isnan(b0))[0])
np.save('W0.npy', W0); np.save('b0.npy', b0)
