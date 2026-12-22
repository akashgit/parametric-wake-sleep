import torch, numpy as np, model
torch.set_printoptions(precision=2, sci_mode=False, linewidth=200)
m = model.load('B.pt')
B0 = m.blocks[0]
# all 1000x? use a0,b0 grid with random other digits
rng = np.random.default_rng(0)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
with torch.no_grad():
    x0 = m.tok(s) + m.pos(torch.arange(12))
    attn_out = B0.attn(x0)
# per head contributions at pos 7
D = 128; hd = 32
with torch.no_grad():
    q, k, v = B0.qkv(B0.ln1(x0)).split(D, 2)
print('attn out at pos7 shape', attn_out.shape)
a0 = a % 10; b0 = b % 10
o = attn_out[:, 7].numpy()
M = np.zeros((10, 10, 128))
for i in range(10):
    for j in range(10):
        M[i, j] = o[(a0 == i) & (b0 == j)].mean(0)
A = M.mean(1); Bm = M.mean(0); mu = M.mean((0, 1))
add = A[:, None] + Bm[None] - mu
res = M - add
print('var M', ((M - mu) ** 2).sum((2)).mean(), 'resid nonadd', (res ** 2).sum(2).mean())
print('within-cell var', np.mean([((o[(a0 == i) & (b0 == j)] - M[i, j]) ** 2).sum(1).mean() for i in range(10) for j in range(10)]))
Ac = A - A.mean(0); Bc = Bm - Bm.mean(0)
print('norm A', (Ac ** 2).sum(1).mean(), 'norm B', (Bc ** 2).sum(1).mean(), 'norm A-B', ((Ac - Bc) ** 2).sum(1).mean())
# symmetric part
sym = (M + M.transpose(1, 0, 2)) / 2; asym = (M - M.transpose(1, 0, 2)) / 2
print('sym', ((sym - mu) ** 2).sum(2).mean(), 'asym', (asym ** 2).sum(2).mean())
# PCA of Ac
U, S, Vt = np.linalg.svd(Ac); print('A sing', S.round(2))
# cos structure
print('Gram A', (Ac @ Ac.T).round(1))
