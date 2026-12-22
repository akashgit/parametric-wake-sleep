import numpy as np
d = np.load('B.npz'); W0, b0, W1, b1 = d['W0'], d['b0'], d['W1'], d['b1']
A, B = W0[:10], W0[10:20]
pre = A[:, None, :] + B[None, :, :] + b0       # [a,b,j]
fire = pre > 0
S = np.add.outer(np.arange(10), np.arange(10))
for j in range(64):
    tags = []
    # is firing a function of a+b?
    ok = all(len(set(fire[:, :, j][S == s])) == 1 for s in range(19))
    if ok:
        on = [s for s in range(19) if fire[:, :, j][S == s][0]]
        tags.append(f'fires iff a+b in {on}')
    for m in (2, 3, 4, 5):
        if all(len(set(fire[:, :, j][S % m == r])) == 1 for r in range(m)):
            tags.append(f'firing depends only on (a+b) mod {m}: on for residues {[r for r in range(m) if fire[:, :, j][S % m == r][0]]}')
            break
    # monotone units: correlation of pre with a+b
    cr = np.corrcoef(pre[:, :, j].ravel(), S.ravel())[0, 1]
    if abs(cr) > 0.9: tags.append(f'pre-act corr with a+b = {cr:.2f}')
    # where does it push: argmax/argmin of W1 row
    if tags:
        print(j, '|', '; '.join(tags), '| W1 top classes', np.argsort(-W1[j])[:3], 'bottom', np.argsort(W1[j])[:3])
# Fourier view of the hidden->logit readout: power of W1 rows' class-DFT
F = np.abs(np.fft.rfft(W1 - W1.mean(1, keepdims=True), axis=1))**2
print('W1 class-frequency power (k=0..9):', (F.sum(0) / F.sum()).round(3))
FA = np.abs(np.fft.rfft(A - A.mean(0), axis=0))**2
print('W0[a] digit-frequency power (k=0..5):', (FA.sum(1) / FA.sum()).round(3))
