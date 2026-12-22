"""Invisibility checks on the saved edit under '+'."""
from common import *
import os
from stageB import build_stageB
mE = model.load(os.path.join(ROOT, 'edited.pt')); mE.eval(); mB = loadB()
_, iA, iB = build_stageB()
B = torch.load(os.path.join(ROOT, 'B.pt'), map_location='cpu'); E = torch.load(os.path.join(ROOT, 'edited.pt'), map_location='cpu')
new1 = ((E['blocks.1.fc.weight'] - B['blocks.1.fc.weight']).abs().sum(1) > 0).nonzero()[:, 0]
new0 = iB['units0']
_, _, sp = data(20000, seed=99)
_, c = run(mE, sp)
print("max activation of the 34 new MLP0 units under '+':", float(c[1]['mlp_hidden'][:, :, new0].max()))
print("max activation of the 39 new MLP1 units under '+':", float(c[2]['mlp_hidden'][:, :, new1].max()))
U = iB['U'].float()
print("max |U component| of LN-normalized layer-1 input / MLP1 input under '+':",
      float((normed(pre_attn1(mE, sp[:, :11])) @ U).abs().max()), float((normed(pre_mlp1(mE, sp[:, :11])) @ U).abs().max()))
with torch.no_grad():
    d = (mE(sp[:, :11])[:, 7:] - mB(sp[:, :11])[:, 7:]).abs()
print("logit change vs B at answer positions under '+': max %.3f  mean %.4f" % (float(d.max()), float(d.mean())))
