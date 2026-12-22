import torch, numpy as np, model
torch.set_printoptions(precision=2, sci_mode=False, linewidth=200)
m = model.load('B.pt')
for k, v in m.state_dict().items(): print(k, tuple(v.shape))
print(model.accuracy(m, 10), model.accuracy(m, 11))
rng = np.random.default_rng(0)
a = rng.integers(0, 1000, 500); b = rng.integers(0, 1000, 500)
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): m(s, cache=cache)
for L in (1, 2):
    att = cache[L]['attn'].mean(0)  # h, q, k
    for h in range(4):
        print(f'L{L-1} H{h}')
        print(att[h, 6:11, :])
