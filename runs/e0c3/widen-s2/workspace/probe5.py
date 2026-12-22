import torch, numpy as np, model
torch.set_printoptions(precision=3, sci_mode=False, linewidth=200)
m = model.load('B.pt')
rng = np.random.default_rng(2)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): m(s[:, :11], cache=cache)
x1 = cache[1]['resid']
sig = x1.std(-1, unbiased=False)
for j in range(11):
    print('pos', j, 'sigma L1 in: mean %.3f relstd %.4f min %.3f max %.3f' % (sig[:, j].mean(), sig[:, j].std() / sig[:, j].mean(), sig[:, j].min(), sig[:, j].max()))
blk = m.blocks[1]
with torch.no_grad():
    _, k, _ = blk.qkv(blk.ln1(x1)).split(128, 2)
# separability of keys at a positions per head: for target position t vs others in {0,1,2}
for hd in range(4):
    K = k[..., hd * 32:(hd + 1) * 32]
    for t in (0, 1, 2):
        others = [j for j in (0, 1, 2) if j != t]
        mu_t = K[:, t].mean(0)
        u = mu_t - torch.stack([K[:, j].mean(0) for j in others]).mean(0)
        u = u / u.norm()
        st = K[:, t] @ u
        so = torch.stack([K[:, j] @ u for j in others], 1)
        marg = (st[:, None] - so).min()
        print(f'head {hd} target pos {t}: min margin along unit u {marg:.3f}, spread target std {st.std():.3f}, mean gap {(st[:, None] - so).mean():.3f}')
