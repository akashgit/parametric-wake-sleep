"""For each layer-1 head, find head-space value directions eps whose output W_O eps is quiet both under '+' (LN2-normalized
MLP1 input variance) and under '-' (junk at answer positions), and orthogonal to the features."""
from common import *
from stageC import build_stageC
sdC, iA, iB, iC = build_stageC()
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
F = iC['F'].double()
_, _, sp = data(4000, seed=7)
xp = pre_mlp1(mC, sp[:, :11]).double()
np_ = normed(xp)[:, 7:11].reshape(-1, 128)        # '+' LN2 inputs at answer positions (normalized)
Sp = torch.cov(np_.T)
a, b, sm = data(4000, seed=8, op=model.MINUS)
xm = pre_mlp1(mC, sm[:, :11]).double()
Z = torch.cat([xm[:, P] - xm[:, P].mean(0) for P in (7, 8, 9, 10)])
Sm = Z.T @ Z / len(Z)                                # '-' raw junk
sig = float(xm[:, 7:11].std(-1).mean())
print('minus LN2 sigma', sig)
Sm_n = Sm / sig ** 2
Wo = sdC['blocks.1.proj.weight'].double()
PF = F @ F.T
for h in range(4):
    Wh = Wo[:, h * 32:(h + 1) * 32]
    G = Wh.T @ Wh
    for name, S in (('plus', Sp), ('minus', Sm_n), ('both', Sp + Sm_n + 10 * PF)):
        A = Wh.T @ S @ Wh
        ev, V = torch.linalg.eigh(torch.linalg.solve(G, A))  # not symmetric in general; use generalized via cholesky
        L = torch.linalg.cholesky(G); Li = torch.linalg.inv(L)
        ev, Y = torch.linalg.eigh(Li @ A @ Li.T)
        print('head', h, name, 'smallest normalized var (sqrt):', ev.clamp(min=0).sqrt()[:4].numpy())
