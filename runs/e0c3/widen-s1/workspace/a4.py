import torch, numpy as np, model as M
import torch.nn.functional as F
m = M.load('B.pt')
rng = np.random.default_rng(1)
N = 20000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = M.make(a, b, M.PLUS)

def acts(x_idx):
    x = m.tok(x_idx) + m.pos(torch.arange(x_idx.shape[1]))
    out = {'emb': x}
    for L, blk in enumerate(m.blocks):
        x = x + blk.attn(x); out[f'mid{L}'] = x
        x = x + blk.out(F.relu(blk.fc(blk.ln2(x)))); out[f'post{L}'] = x
    return out

with torch.no_grad():
    A = acts(s[:, :11])
a0 = a % 10; b0 = b % 10
for key in ['mid0', 'post0', 'mid1', 'post1']:
    X = A[key][:, 7].numpy()
    mu = np.zeros((10, 10, 128)); cnt = np.zeros((10, 10))
    for i in range(10):
        for j in range(10):
            sel = (a0 == i) & (b0 == j); mu[i, j] = X[sel].mean(0)
    resid = X - mu[a0, b0]
    noise = np.sqrt((resid ** 2).sum(1).mean())
    asym = np.mean([np.linalg.norm(mu[i, j] - mu[j, i]) for i in range(10) for j in range(10) if i != j])
    spread = np.mean([np.linalg.norm(mu[i, j] - mu.reshape(-1, 128).mean(0)) for i in range(10) for j in range(10)])
    print(key, 'noise', noise.round(2), 'asym', asym.round(2), 'spread', spread.round(2))
