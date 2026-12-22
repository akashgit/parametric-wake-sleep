import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0, B1 = m.blocks
rng = np.random.default_rng(1)
N = 3000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
s = model.make(a, b, 10)
x0 = m.tok(s) + m.pos(torch.arange(12))
# queries of layer 0 at answer positions 7..10
q, k, v = B0.qkv(B0.ln1(x0)).split(128, 2)
Wk = B0.qkv.weight[128:256]; bk = B0.qkv.bias[128:256]
# score to a candidate pos-3 vector y (LN output): s_h(p) = q_h(p) . (Wk y + bk)_h / sqrt(32)
# linear functionals on y: for each head h, position p, average query
for p in range(4, 11):
    qq = q[:, p].view(N, 4, 32)
    # current max score to other keys
    kk = k.view(N, 12, 4, 32)
    sc = torch.einsum('nhd,njhd->nhj', qq, kk[:, :p + 1]) / 32 ** 0.5
    print(p, 'max score others per head (mean over n):', sc.max(-1).values.mean(0).numpy(), ' std of query dir', )
# gamma/beta of ln1
print('ln1 gamma mean', B0.ln1.weight.mean().item(), 'beta norm', B0.ln1.bias.norm().item())
# For the y direction: maximize min over heads/positions/samples of score. Use mean query per (h,p) and solve.
F = []
for p in range(7, 11):
    qq = q[:, p].view(N, 4, 32).mean(0)
    for h in range(4):
        F.append((qq[h] @ Wk[h * 32:(h + 1) * 32]) / 32 ** 0.5)  # functional on y (128)
F = torch.stack(F)  # 16 x 128
print('functional norms', F.norm(dim=1).numpy())
# choose z = direction maximizing all: least-norm z with F z = 1 (all equal), then scale to LN norm
g = B0.ln1.weight
# y = g * zhat*sqrt(128) + beta ; set u = g*zhat ; F(g*zhat) ...
Fg = F * g[None]
zt = torch.linalg.lstsq(Fg, torch.ones(16, 1)).solution[:, 0]
zt = zt - zt.mean()
zhat = zt / zt.std(unbiased=False)
y = g * zhat + B0.ln1.bias
print('scores from y per (p,h):', (F @ y + 0).view(4, 4).numpy())
