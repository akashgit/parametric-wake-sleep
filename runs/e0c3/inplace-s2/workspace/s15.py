import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0, B1 = m.blocks
rng = np.random.default_rng(4)
N = 20000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
x = m.tok(s) + m.pos(torch.arange(12))
x1 = B0(x)
xm = x1 + B1.attn(x1)
ad = np.stack([(a // 10 ** i) % 10 for i in range(3)], 1)
bd = np.stack([(b // 10 ** i) % 10 for i in range(3)], 1)
tr, te = slice(0, 14000), slice(14000, None)
for i in range(3):
    X = B1.ln2(xm[:, 7 + i]).numpy()
    y = (ad[:, i] + bd[:, i]) % 10
    mus = np.stack([X[tr][y[tr] == k].mean(0) for k in range(10)])
    R = X[tr] - mus[y[tr]]
    Sig = R.T @ R / len(R) + 1e-4 * np.eye(128)
    W = np.linalg.solve(Sig, mus.T).T  # 10 x128
    c = -0.5 * (W * mus).sum(1)
    sc = X[te] @ W.T + c
    pred = sc.argmax(1)
    srt = np.sort(sc, 1)
    print('pos', 7 + i, 'LDA acc s mod 10:', (pred == y[te]).mean(), 'min margin', (srt[:, -1] - srt[:, -2]).min().round(2))
