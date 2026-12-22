import json, numpy as np
np.set_printoptions(precision=4, suppress=True, linewidth=220)
R = json.load(open('r1.json'))['outputs']
H = np.array([o['hidden'] for o in R]); L = np.array([o['logits'] for o in R])
print('sample logits', L[90][:6], 'hidden', H[90][:6])
Ha = np.c_[H, np.ones(len(H))]
# identify B's existing output layer from B's own hidden->logit pairs (well-posed, rank 65)
M, *_ = np.linalg.lstsq(Ha, L, rcond=None)
res = Ha @ M - L
print('max resid', np.abs(res).max(), 'add-part resid', np.abs(res[85:]).max())
W1, b1 = M[:64], M[64]
print('dist of W1 to 4dp grid', np.abs(W1 * 1e4 - np.round(W1 * 1e4)).max() / 1e4)
np.savez('w1.npz', W1=W1, b1=b1)
