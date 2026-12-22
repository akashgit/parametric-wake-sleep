import torch, numpy as np, model as M
import torch.nn.functional as F
torch.set_grad_enabled(False)
m = M.load('B.pt')
rng = np.random.default_rng(1)
N = 5000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = M.make(a, b, M.PLUS)
x = m.tok(s[:, :11]) + m.pos(torch.arange(11))
def sig(x): return x.std(-1, unbiased=False)
for L, blk in enumerate(m.blocks):
    print('L', L, 'ln1 sigma mean/cv per pos', [(f'{sig(x)[:, p].mean():.2f}', f'{(sig(x)[:, p].std()/sig(x)[:, p].mean()):.3f}') for p in range(11)])
    x = x + blk.attn(x)
    print('L', L, 'ln2 sigma mean/cv per pos', [(f'{sig(x)[:, p].mean():.2f}', f'{(sig(x)[:, p].std()/sig(x)[:, p].mean()):.3f}') for p in range(11)])
    x = x + blk.out(F.relu(blk.fc(blk.ln2(x))))
print('lnf sigma', [(f'{sig(x)[:, p].mean():.2f}', f'{(sig(x)[:, p].std()/sig(x)[:, p].mean()):.3f}') for p in range(11)])
