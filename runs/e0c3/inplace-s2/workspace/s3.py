import torch, numpy as np, model
np.set_printoptions(precision=2, suppress=True, linewidth=200)
m = model.load('B.pt')
B0 = m.blocks[0]
# all pairs a0,b0 with fixed other digits
a = np.array([100 * 3 + 10 * 5 + i for i in range(10) for j in range(10)])
b = np.array([100 * 2 + 10 * 7 + j for i in range(10) for j in range(10)])
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): m(s, cache=cache)
att = cache[1]['attn']  # N,h,q,k
for h in range(4):
    print('head', h, 'weight on a0 (pos2) at pos7; rows a0, cols b0')
    print(att[:, h, 7, 2].reshape(10, 10).numpy())
