import torch, numpy as np, model
np.set_printoptions(precision=4, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0, B1 = m.blocks
rng = np.random.default_rng(1)
N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
s = model.make(a, b, 11); s[:, 3] = 10
x = m.tok(s) + m.pos(torch.arange(12))
x1 = B0(x)
Y = B1.ln1(x1).numpy()
for j in range(7):
    Z = Y[:, j]
    d = s[:, j].numpy()
    mu = np.stack([Z[d == k].mean(0) for k in range(10)]) if j != 3 else Z.mean(0, keepdims=True)
    within = Z - mu[d if j != 3 else 0 * d]
    sv = np.linalg.svd(within, compute_uv=False)
    print(j, 'within-digit resid rms', np.sqrt((within ** 2).sum(1).mean()).round(3), 'top sv', (sv[:6] / np.sqrt(N)).round(3),
          'norm of mean', np.linalg.norm(mu, axis=1).mean().round(2))
    sig = (x1[:, j] - x1[:, j].mean(-1, keepdim=True)).std(-1, unbiased=False).numpy()
    print('   sigma range', sig.min().round(3), sig.max().round(3), 'rel std', (sig.std() / sig.mean()).round(4))
