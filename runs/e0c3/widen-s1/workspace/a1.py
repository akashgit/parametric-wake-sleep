import torch, numpy as np, model as M
torch.set_printoptions(precision=2, sci_mode=False, linewidth=200)
m = M.load('B.pt')
print(M.accuracy(m, M.PLUS), M.accuracy(m, M.MINUS))
rng = np.random.default_rng(0)
a = rng.integers(0, 1000, 500); b = rng.integers(0, 1000, 500)
s = M.make(a, b, M.PLUS)
cache = []
with torch.no_grad(): m(s[:, :11], cache)
for L in (1, 2):
    att = cache[L]['attn'].mean(0)  # h, q, k
    for h in range(4):
        print(f"layer{L-1} head{h}")
        for q in range(6, 11):
            print(q, att[h, q, :q+1].numpy().round(2))
