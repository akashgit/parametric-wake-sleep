from common import *
from stageB import build_stageB
sd, iA, iB = build_stageB()
m = model.GPT(); m.load_state_dict(sd); m.eval()
a, b, sm = data(3000, seed=4, op=model.MINUS)
_, c = run(m, sm)
att0 = c[1]['attn']
print('layer-0 min weight on pos3 at positions 4..10, per head:', [float(att0[:, h, 4:11, 3].min()) for h in range(4)])
print('1 - that:', [float(1 - att0[:, h, 4:11, 3].min()) for h in range(4)])
u0 = iB['units0']
W = sd['blocks.0.fc.weight'][u0]
print('readout row norms (fc, new units):', W.norm(dim=1).numpy().round(1))
# MLP0 input deviation from deterministic inputs
seqs = torch.tensor([[5, 5, 5, model.MINUS, v, v, v, model.EQ, v, v, v, v] for v in range(10)])
Xd = normed(pre_mlp0(m, seqs[:, :11]))
X = normed(pre_mlp0(m, sm[:, :11]))
dev = []
for p in range(4, 11):
    ref = Xd[sm[:, p] if p != 7 else torch.zeros(len(sm), dtype=torch.long), p] if p != 7 else Xd[0, 7].expand(len(sm), -1)
    dev.append(float((X[:, p] - ref).norm(dim=-1).max()))
print('max |MLP0 input - deterministic| per position 4..10:', np.round(dev, 7))
