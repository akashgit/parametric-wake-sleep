from common import *
from stageB import build_stageB
sd, iA, iB = build_stageB()
m = model.GPT(); m.load_state_dict(sd); m.eval()
U = iB['U'].float()
_, _, sp = data(2000, seed=3)
with torch.no_grad():
    x0 = m.tok(sp[:, :11]) + m.pos(torch.arange(11)); a0 = m.blocks[0].attn(x0); y0 = x0 + a0
    h = torch.relu(m.blocks[0].fc(m.blocks[0].ln2(y0))); mo = m.blocks[0].out(h)
for n, t in (('emb', x0), ('attn0', a0), ('emb+attn0', y0), ('mlp0', mo)):
    print(n, float((t @ U).abs().max()))
print('ones.U', float(U.sum(0).abs().max()))
print('U orthonormal err', float((U.T @ U - torch.eye(U.shape[1])).abs().max()))
