"""Under '+': how far do stage-0/1 edits move the residual at answer positions, by component."""
from common import *
import build0, build1, copy
mo = model.load('B.pt')
m = model.load('B.pt')
info = build0.stage0(m, verbose=False); m0 = copy.deepcopy(m)
info1 = build1.stage1(m, info, verbose=False)
sa, _, _ = data(6000, 7, 10)
Ro, R0, R1 = run(mo, sa), run(m0, sa), run(m, sa)
P = slice(7, 11)
def nrm(x): return x[:, P].norm(dim=-1).mean(0).numpy().round(4)
print('typical |x1| at answer pos', nrm(Ro['x1']))
print('stage0: x1 change (layer-0 output) ', nrm(R0['x1'] - Ro['x1']))
# per-head outputs at layer 1, computed from each model's own x1
def heads(mm, R):
    B = mm.blocks[1]; y = B.ln1(R['x1'])
    _, _, v = B.qkv(y).split(128, 2); v = v.view(len(y), 12, 4, 32).transpose(1, 2)
    return [(R['att1'][:, h] @ v[:, h]) @ B.proj.weight[:, 32 * h:32 * h + 32].T for h in range(4)], B.proj.bias
H0, b0 = heads(m0, R0); H1, b1 = heads(m, R1)
for h in range(4):
    d = H1[h] - H0[h]
    if h == 1: d = d - d[:, P].mean((0, 1))   # H1 is mean-ablated; compare its variation only
    print('stage1 head', h, 'output change at answer pos (mean |.|)', nrm(d))
print('stage1 proj.bias change', (b1 - b0).norm().item())
print('stage1 total xb change', nrm(R1['xb'] - R0['xb']))
# H1 new output variation under add
print('H1 new output std at answer pos', nrm(H1[1] - H1[1][:, P].mean((0, 1))))
