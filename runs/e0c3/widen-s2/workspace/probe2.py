import torch, numpy as np, model
torch.set_printoptions(precision=3, sci_mode=False, linewidth=200)
m = model.load('B.pt')
blk = m.blocks[0]
# layer-0 attention output at pos 7 for all (a0,b0), a=10*?+a0
A, Bv = np.meshgrid(np.arange(10), np.arange(10), indexing='ij')
a = 450 + A.ravel(); b = 230 + Bv.ravel()
s = model.make(a, b, 10)[:, :8]
with torch.no_grad():
    x = m.tok(s) + m.pos(torch.arange(8))
    att_out = blk.attn(x)[:, 7]  # (100,128)
V = att_out.view(10, 10, 128)
sym = (V - V.transpose(0, 1)).norm(dim=-1)
gen = (V.view(100, 1, 128) - V.view(1, 100, 128)).norm(dim=-1)
print('mean asym diff', sym.mean().item(), 'mean pair diff', gen.mean().item())
# variance explained by sum a0+b0
ssum = torch.tensor((A + Bv).ravel())
Vf = att_out - att_out.mean(0)
tot = (Vf ** 2).sum()
means = torch.stack([Vf[ssum == k].mean(0) for k in range(19)])
expl = sum(((ssum == k).sum() * (means[k] ** 2).sum()) for k in range(19))
print('frac var explained by sum', (expl / tot).item())
