"""'+' feature leakage and '-' junk spectrum at answer positions (after layer-1 attention, before LN2)."""
from common import *
from stageC import build_stageC
sdC, iA, iB, iC = build_stageC()
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
F = iC['F'].float(); names = iC['names']
np.set_printoptions(linewidth=220, precision=4, suppress=True)
_, _, sp = data(4000, seed=7)
xn = normed(pre_attn1(mC, sp[:, :11]))
phi = xn @ F
print(names)
print("'+' phi mean per pos 0..10 (rows)"); print(phi.mean(0).numpy())
print("'+' phi std per pos"); print(phi.std(0).numpy())
# '-' : residual entering LN2 at answer positions; junk = deviation not explained by (position, token at pos, digits)
a, b, sm = data(4000, seed=8, op=model.MINUS)
x2 = pre_mlp1(mC, sm[:, :11])
Z = torch.cat([x2[:, P].double() - x2[:, P].double().mean(0) for P in (7, 8, 9, 10)])
Z = Z - Z @ F.double() @ F.double().T
ev = torch.linalg.eigvalsh(Z.T @ Z / len(Z)).clamp(min=0).sqrt()
print('union junk spectrum (sqrt eig) counts >1e-2,>1e-3,>1e-4:', int((ev > 1e-2).sum()), int((ev > 1e-3).sum()), int((ev > 1e-4).sum()))
print(ev.numpy()[::-1][:60])
for P in (7, 8, 9, 10):
    z = x2[:, P].double()
    z = z - z @ F.double() @ F.double().T
    zc = z - z.mean(0)
    ev = torch.linalg.eigvalsh(zc.T @ zc / len(zc))
    print('P', P, 'raw nonfeature norm', float(z.norm(dim=1).mean()), ' junk eig (sqrt) smallest/largest', ev.clamp(min=0).sqrt()[:5].numpy(), ev.sqrt()[-3:].numpy())
