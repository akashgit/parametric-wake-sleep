import torch, numpy as np, model
torch.set_printoptions(precision=3, sci_mode=False, linewidth=200)
m = model.load('B.pt')
rng = np.random.default_rng(1)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): logits = m(s[:, :11], cache=cache)
# margins of addition
lg = logits[:, 7:11]
tgt = s[:, 8:12]
corr = lg.gather(-1, tgt[..., None])[..., 0]
lg2 = lg.clone(); lg2.scatter_(-1, tgt[..., None], -1e9)
print('min logit margin per pos', (corr - lg2.max(-1).values).min(0).values)
x1 = cache[1]['resid']  # input to block 1
blk = m.blocks[1]
with torch.no_grad():
    h = blk.ln1(x1)
    q, k, v = blk.qkv(h).split(128, 2)
D = s.numpy()
for hd in range(4):
    vv = v[..., hd * 32:(hd + 1) * 32]
    for j in [0, 1, 2, 4, 5, 6]:
        X = vv[:, j]; lab = D[:, j]
        mu = torch.stack([X[lab == d].mean(0) for d in range(10)])
        within = torch.cat([X[lab == d] - mu[d] for d in range(10)])
        # readout: min-norm z with z.(mu_d - mean) = d - 4.5
        M = mu - mu.mean(0)
        z = torch.linalg.pinv(M) @ (torch.arange(10.) - 4.5)
        proj_noise = (within @ z).std()
        print(f'L1 head {hd} pos {j}: digit R2 {1 - within.var(0).sum() / X.var(0).sum():.3f}  pinv readout noise std {proj_noise:.3f}')
# variance spectrum of residual stream input to MLP1 / LN outputs
for L in (1, 2):
    R = cache[L]['resid'][:, :11].reshape(-1, 128)
    ev = torch.linalg.eigvalsh(torch.cov(R.T))
    print('resid', L, 'eigs smallest', ev[:12], 'largest', ev[-5:])
