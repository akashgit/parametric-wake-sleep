from common import *
import build0, build1, copy
m0 = model.load('B.pt')
info = build0.stage0(m0, verbose=False)
info1 = build1.stage1(m0, info, verbose=False)
B1 = m0.blocks[1]
ss, _, _ = data(6000, 91, 11); sa, _, _ = data(6000, 92, 10)
X = torch.cat([run(m0, ss)['xb'][:, 7:11], run(m0, sa)['xb'][:, 7:11]]).reshape(-1, 128)
Xc = X - X.mean(-1, keepdim=True)
Cc = torch.eye(128) - 1.0 / 128
M2 = Cc @ (Xc.T @ Xc / len(Xc)) @ Cc + 1e3 * torch.ones(128, 128) / 128
for v_ in list(info['psi'].values()) + [info1['omega']]: M2 += 1e3 * torch.outer(v_, v_)
ev_, U = torch.linalg.eigh(M2)
u = U[:, 0]
print('second moment along u', ev_[0].item())
for c in [1.0, 2.0, 3.0, 5.0]:
    m = copy.deepcopy(m0)
    m.blocks[1].proj.bias += c * u
    print(c, 'add acc', model.accuracy(m, 10, n=4000))
