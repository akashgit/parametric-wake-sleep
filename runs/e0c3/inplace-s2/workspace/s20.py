from common import *
import build0
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
B0 = m.blocks[0]
ss, _, _ = data(10000, 71, 11); sa, _, _ = data(10000, 72, 10)
Rs, Ra = run(m, ss), run(m, sa)
H = torch.cat([Rs['h0'][:, :11], Ra['h0'][:, :11]])
toks = torch.cat([ss[:, :11], sa[:, :11]])
sub = torch.cat([torch.ones(len(ss), 11, dtype=torch.bool), torch.zeros(len(sa), 11, dtype=torch.bool)])
pos = torch.arange(11).expand(len(toks), 11)
isb = (pos >= 4) & (pos <= 6)
for k, u in info['units'].items():
    pre = H[:, :, u[0]] - H[:, :, u[1]]
    if k == 'F': tgt = sub & isb
    elif k[0] == 'P': tgt = sub & (pos == int(k[1:]))
    else: tgt = sub & isb & (toks == int(k[1:]))
    print(k, 'target min %.3f max %.3f | non-target max %.3f' % (pre[tgt].min(), pre[tgt].max(), pre[~tgt].max()))
    bad = (~tgt) & (pre > 0.01)
    if bad.any():
        print('   n bad', int(bad.sum()), 'sub frac', sub[bad].float().mean().item(), 'pos hist', torch.bincount(pos[bad], minlength=11).tolist(), 'tok hist', torch.bincount(toks[bad], minlength=13).tolist())
