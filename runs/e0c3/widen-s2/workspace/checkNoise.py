import torch, model
from common import *
sd = torch.load('stageC.pt'); g = build_model(sd)
P = torch.load('P.pt')
tokW, posW = sd['tok.weight'], sd['pos.weight']
VT = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]
rows = [tokW[t] for t in VT] + [posW[j] for j in range(12)] + [torch.ones(128)]
r_dig = solve_functional(rows, [float(t) if t < 10 else 0. for t in VT] + [0.] * 12 + [0.], list(P))
s = torch.cat([data(model.MINUS, 2000, 5), data(model.PLUS, 2000, 6)])
blk = g.blocks[0]
with torch.no_grad():
    x = g.tok(s[:, :11]) + g.pos(torch.arange(11))
    xm = x + blk.attn(x)
idx = s[:, :11]
val = xm @ r_dig
isd = idx < 10
err = (val - idx.double())[isd]
print('r_dig readout of own token, noise: max abs', err.abs().max().item(), 'std', err.std().item())
for j in range(11):
    e = (val[:, j] - idx[:, j].double() * (idx[:, j] < 10))
    print(j, 'max err %.3f' % e.abs().max().item())
for p in range(3, 11):
    tg = [0.] * 12; tg[p] = 1.
    r = solve_functional(rows, [0.] * 12 + tg + [0.], list(P))
    v = xm @ r
    on = v[:, p]; off = torch.cat([v[:, :p], v[:, p + 1:]], 1)
    print('pos code', p, 'on min %.3f max %.3f ; off max %.3f' % (on.min(), on.max(), off[:, 3:].max() if p > 3 else off.max()))
