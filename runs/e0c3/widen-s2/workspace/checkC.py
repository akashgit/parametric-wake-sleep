import torch, model
from common import *
sd = torch.load('stageC.pt'); g = build_model(sd)
P = torch.load('P.pt')
names = ['m', 'phi', 'l01', 'l02', 'l11', 'l12', 'l21', 'l22']
s = data(model.MINUS, 500, 5)
cache = []
with torch.no_grad(): g(s[:, :11], cache=cache)
att = cache[1]['attn']
print('flag head attn to pos3, min over positions 3..10:', att[:, 3, 3:11, 3].min().item())
for h in range(3):
    print(f'head {h} at pos3 attn to pos {h}: min', att[:, h, 3, h].min().item())
blk = g.blocks[0]
with torch.no_grad():
    x = g.tok(s[:, :11]) + g.pos(torch.arange(11))
    xm = x + blk.attn(x)
proj = xm @ P[:8].T
print('phi at pos>=3 min/max', proj[:, 3:, 1].min().item(), proj[:, 3:, 1].max().item(), ' at pos<3', proj[:, :3, 1].abs().max().item())
for h in range(3):
    d = s[:, h]
    ratio = proj[:, 3, 2 + 2 * h] / proj[:, 3, 3 + 2 * h]
    print(f'lane ratio head {h} at pos3 vs digit: max err', (ratio - d).abs().max().item())
print('sigma ln2 at pos>=3', torch.sqrt(((xm - xm.mean(-1, keepdim=True)) ** 2).mean(-1))[:, 3:].min().item(), torch.sqrt(((xm - xm.mean(-1, keepdim=True)) ** 2).mean(-1))[:, 3:].max().item())
