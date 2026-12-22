"""Carry-path ablations on the ORIGINAL B (teacher forced, mean-ablation of single head outputs)."""
import numpy as np, torch, model as M
import torch.nn.functional as F
torch.set_grad_enabled(False)
m = M.load('B.pt')
rng = np.random.default_rng(0); N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
S = M.make(a, b, M.PLUS); X = S[:, :11]; Y = S[:, 8:12].numpy()
carry0 = (a % 10 + b % 10) >= 10
carry1 = ((a // 10) % 10 + (b // 10) % 10 + carry0) >= 10
def run(abl=()):
    x = m.tok(X) + m.pos(torch.arange(11)); outs = {}
    for L, blk in enumerate(m.blocks):
        q, k, v = blk.qkv(blk.ln1(x)).split(128, 2)
        q, k, v = (t.view(N, 11, 4, 32).transpose(1, 2) for t in (q, k, v))
        att = ((q @ k.transpose(-1, -2)) / 32 ** .5).masked_fill(torch.triu(torch.ones(11, 11, dtype=torch.bool), 1), -1e9).softmax(-1)
        y = att @ v
        for (l2, h, p) in abl:
            if l2 == L: y[:, h, p] = y[:, h, p].mean(0)
        x = x + blk.proj(y.transpose(1, 2).reshape(N, 11, 128))
        x = x + blk.out(F.relu(blk.fc(blk.ln2(x))))
    return m.head(m.lnf(x))[:, 7:11].argmax(-1).numpy()
def rep(name, abl, j, split):
    ok = run(abl)[:, j] == Y[:, j]
    print(f'{name:45s} c{j} acc {ok.mean():.3f} | carry-in=1: {ok[split].mean():.3f}  carry-in=0: {ok[~split].mean():.3f}')
rep('none', (), 1, carry0)
rep('L1 heads 2+3 at pos 8 (read pos 7)', ((1, 2, 8), (1, 3, 8)), 1, carry0)
rep('L1 heads 0+2+3 at pos 8', ((1, 0, 8), (1, 2, 8), (1, 3, 8)), 1, carry0)
rep('none', (), 2, carry1)
rep('L1 head 1 at pos 9 (reads pos 4 = a2,b2 site)', ((1, 1, 9),), 2, carry1)
rep('L0 head 0 at pos 9 (reads a1,b1 weakly)', ((0, 0, 9),), 2, carry1)
rep('L0 heads 0,1,2 at pos 4 (a2 into b2 site)', ((0, 0, 4), (0, 1, 4), (0, 2, 4)), 2, carry1)
