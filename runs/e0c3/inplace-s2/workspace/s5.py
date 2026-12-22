import torch, numpy as np, model
np.set_printoptions(precision=2, suppress=True, linewidth=200)
m = model.load('B.pt')
rng = np.random.default_rng(1)
N = 5000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): m(s, cache=cache)
for L in (1, 2):
    h = cache[L]['mlp_hidden']  # N,12,512
    act = (h > 0).float().mean(0)  # 12,512
    mx = h.amax(0)
    print('layer', L - 1)
    print(' units never active at any pos 0..10:', int((mx[:11].amax(0) <= 0).sum()))
    print(' units never active at answer pos 7..10:', int((mx[7:11].amax(0) <= 0).sum()))
    print(' active frac per position:', act.mean(1).numpy())
    # contribution norm: mean |h| * ||out col||
    W = m.blocks[L - 1].out.weight.norm(dim=0)
    contrib = (h[:, 7:11].abs().mean((0, 1)) * W)
    print(' units with tiny contribution (<1e-3):', int((contrib < 1e-3).sum()), ' <1e-2', int((contrib < 1e-2).sum()))
