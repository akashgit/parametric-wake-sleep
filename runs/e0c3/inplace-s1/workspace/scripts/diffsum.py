from common import *
import os
B = torch.load(os.path.join(ROOT, 'B.pt'), map_location='cpu'); E = torch.load(os.path.join(ROOT, 'edited.pt'), map_location='cpu')
if 'state_dict' in B: B = B['state_dict']
for k in B:
    d = (E[k].double() - B[k].double())
    if d.abs().max() == 0: continue
    if d.dim() == 2:
        rows = int((d.abs().sum(1) > 0).sum()); cols = int((d.abs().sum(0) > 0).sum())
        r = int(torch.linalg.matrix_rank(d, rtol=1e-6))
        print(f'{k:28s} shape {tuple(d.shape)}  changed rows {rows} cols {cols}  rank {r}  max|d| {float(d.abs().max()):.3g}')
    else:
        print(f'{k:28s} shape {tuple(d.shape)}  changed entries {int((d != 0).sum())}  max|d| {float(d.abs().max()):.3g}')
