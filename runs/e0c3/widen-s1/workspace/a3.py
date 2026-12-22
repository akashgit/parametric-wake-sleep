import torch, numpy as np, model as M
m = M.load('B.pt')
rng = np.random.default_rng(0)
a = rng.integers(0, 1000, 500); b = rng.integers(0, 1000, 500)
s = M.make(a, b, M.PLUS)
cache = []
with torch.no_grad(): m(s[:, :11], cache)
for L in (1, 2):
    att = cache[L]['attn']
    for h in range(4):
        print(f"layer{L-1} head{h}")
        for q in range(0, 11):
            mu = att[:, h, q, :q+1].mean(0).numpy(); sd = att[:, h, q, :q+1].std(0).numpy()
            print(q, ' '.join(f'{x:.2f}' for x in mu), '   sd', ' '.join(f'{x:.2f}' for x in sd))
# norms
print('tok norms', m.tok.weight.norm(dim=1).numpy().round(2))
print('pos norms', m.pos.weight.norm(dim=1).numpy().round(2))
print('cos tok plus/minus', torch.cosine_similarity(m.tok.weight[10], m.tok.weight[11], 0))
