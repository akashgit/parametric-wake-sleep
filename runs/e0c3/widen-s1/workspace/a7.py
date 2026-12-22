import torch, numpy as np, model as M
import torch.nn.functional as F
torch.set_grad_enabled(False)
m = M.load('B.pt')
rng = np.random.default_rng(1)
N = 5000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = M.make(a, b, M.PLUS)
x = m.tok(s[:, :11]) + m.pos(torch.arange(11))
xs = [x]
for L, blk in enumerate(m.blocks):
    x = x + blk.attn(x); xs.append(x)
    x = x + blk.out(F.relu(blk.fc(blk.ln2(x)))); xs.append(x)
X = torch.cat([t.reshape(-1, 128) for t in xs]).numpy()
X = X - X.mean(1, keepdims=True)  # LN centering
S2 = X.T @ X / len(X)
ev, evec = np.linalg.eigh(S2)
print('smallest eig of 2nd moment', ev[:20].round(5))
print('largest', ev[-5:].round(2), 'mean', ev.mean().round(3))
# attention at sites with all (a,b) for digit i
for site, apos in [(4, 0), (5, 1), (6, 2)]:
    i = 2 - apos
    A = np.arange(1000); B = rng.integers(0, 1000, 1000)
    ss = M.make(A, B, M.PLUS)
    cache = []; m(ss[:, :11], cache)
    att = cache[1]['attn'][:, :, site, :site+1].numpy()  # N h k
    for h in range(4):
        print('site', site, 'h', h, 'mean att', att[:, h].mean(0).round(2), 'min on apos', att[:, h, apos].min().round(3))
    W = att[:, :3, apos].sum(1)
    print('  W_a(h0..2) min/mean', W.min().round(3), W.mean().round(3))
