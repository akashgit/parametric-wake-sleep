import numpy as np
d = np.load('B.npz'); W0, b0, W1, b1 = [d[k] for k in ['W0', 'b0', 'W1', 'b1']]
np.set_printoptions(precision=2, suppress=True, linewidth=220)
Ea, Eb = W0[:10], W0[10:20]
print('max |Ea-Eb| per unit:', np.abs(Ea - Eb).max(0).round(2))
print('overall corr Ea vs Eb', np.corrcoef(Ea.ravel(), Eb.ravel())[0, 1])
P = Ea[:, None, :] + Eb[None, :, :] + b0  # 10x10x64 preacts
S = np.add.outer(np.arange(10), np.arange(10))
H = np.maximum(P, 0)
# how much of each unit's activation is explained by a+b alone
for k in range(64):
    m = np.array([H[S == s, k].mean() for s in range(19)])
    resid = np.abs(H[:, :, k] - m[S]).max()
    fires = [s for s in range(19) if (H[S == s, k] > 0.05).all()]
    never = [s for s in range(19) if (H[S == s, k] <= 0).all()]
    print(k, 'maxdev-from-sum-fn %.2f' % resid, 'act-by-sum', m.round(1), 'top class', W1[k].argmax(), 'bottom', W1[k].argmin())
# logits as function of sum
L = H.reshape(100, 64) @ W1 + b1
print('logit range', L.min(), L.max())
# Fourier analysis of embeddings in digit
F = np.abs(np.fft.rfft(Ea - Ea.mean(0), axis=0))
print('mean |FFT| of Ea by freq', F.mean(1).round(2))
