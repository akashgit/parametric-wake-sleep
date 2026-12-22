import torch, model
from common import *
sd = torch.load('stageE.pt'); g = build_model(sd)
P = torch.load('P.pt')
names = ['m', 'phi', 'l01', 'l02', 'l11', 'l12', 'l21', 'l22', 'cA0', 'cA1', 'cA2', 'tok',
         'n3', 'n4', 'n5', 'n6', 'n7', 'n8', 'n9', 'n10', 'pa0', 'pa1', 'pa2', 'pb', 'pb2']
C = {n: i for i, n in enumerate(names)}
s = data(model.MINUS, 3000, 17)
cache = []
with torch.no_grad(): g(s[:, :11], cache=cache)
att = cache[2]['attn']
tg = {0: [3, 3, 3], 1: [6, 5, 4], 2: [7, 6, 5]}
for h in range(3):
    for k, p in enumerate((7, 8, 9)):
        print(f'L1 head {h} at p{p} -> pos {tg[h][k]}: min attn {att[:, h, p, tg[h][k]].min():.6f}')
blk = g.blocks[1]
with torch.no_grad():
    x1 = cache[1]['resid']; xm = x1 + blk.attn(x1)
pr = xm @ P.T
for c, dig in (('pa0', 0), ('pa1', 1), ('pa2', 2)):
    for p in (7, 8, 9):
        v = pr[:, p, C[c]]; d = s[:, dig].double()
        sl = (v * d).sum() / (d * d).sum()
        print(f'{c} at p{p}: slope {sl:.5f}  resid max {(v - sl * d).abs().max():.2e}')
for c, srcs in (('pb', {7: 6, 8: 5, 9: 4}), ('pb2', {8: 6, 9: 5})):
    for p, j in srcs.items():
        v = pr[:, p, C[c]]; d = s[:, j].double()
        sl = (v * d).sum() / (d * d).sum()
        print(f'{c} at p{p}: slope {sl:.5f}  resid max {(v - sl * d).abs().max():.2e}')
print('pb2 at p7 max', pr[:, 7, C['pb2']].abs().max().item())
