from common import *
from stageD import build_stageD, CFGD
sd, (iA, iB, iC, iD) = build_stageD()
m = model.GPT(); m.load_state_dict(sd); m.eval()
a, b, sm = data(5000, seed=71, op=model.MINUS)
x2 = pre_mlp1(m, sm[:, :11]).double()
u1 = iD['units1']
fcW = sd['blocks.1.fc.weight'].double(); fcb = sd['blocks.1.fc.bias'].double()
g2, b2 = sd['blocks.1.ln2.weight'].double(), sd['blocks.1.ln2.bias'].double()
l2 = normed(x2) * g2 + b2
pre = l2 @ fcW[u1].T + fcb[u1]               # double-precision pre-activations of the new units
with torch.no_grad():
    l2f = m.blocks[1].ln2(pre_mlp1(m, sm[:, :11]))
    pref = m.blocks[1].fc(l2f)[..., u1].double()
zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
rxi = zD + (CFGD['Lam'] / 500.0) * zB
s, G = CFGD['s'], CFGD['G_r']
mu = iD['mu']
for P in (7, 8, 9):
    xi = x2[:, P] @ rxi
    const = pre[:, P, 0] / s - G / 2
    knot_err = pre[:, P, 1:len(mu)] / s - (xi[:, None] - torch.tensor(mu[:-1])[None])
    print('P', P, 'const-unit gate error (raw xi units): mean %.2f std %.2f' % (float(const.mean()), float(const.std())),
          ' knot pre/s - (xi - theta): mean %.2f std %.2f' % (float(knot_err.mean()), float(knot_err.std())),
          ' float32 vs double pre diff (max, /s): %.2f' % float(((pref[:, P] - pre[:, P]) / s).abs().max()))
