import torch, numpy as np, model, copy
torch.set_grad_enabled(False)
m = model.load('B.pt')
rng = np.random.default_rng(5)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
m(s, cache=cache)
for L in (0, 1):
    h = cache[L + 1]['mlp_hidden'][:, 7:11]  # N,4,512
    mean = h.mean((0, 1))
    W = m.blocks[L].out.weight
    # importance: rms deviation from mean times out-col norm
    imp = ((h - mean) ** 2).mean((0, 1)).sqrt() * W.norm(dim=0)
    order = torch.argsort(imp)
    for k in [120, 160, 200, 250]:
        mm = copy.deepcopy(m)
        B = mm.blocks[L]
        idx = order[:k]
        # mean-ablate: fold mean into out bias, zero unit
        B.out.bias += (B.out.weight[:, idx] * mean[idx]).sum(1)
        B.out.weight[:, idx] = 0
        print('layer', L, 'ablate', k, 'add acc', model.accuracy(mm, 10, n=3000, seed=7))
    torch.save(order, f'order_L{L}.pt')
