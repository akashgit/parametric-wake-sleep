from common import *
from stageD import build_stageD, CFGD, target_dirs
sd, (iA, iB, iC, iD) = build_stageD()
m = model.GPT(); m.load_state_dict(sd); m.eval()
a, b, sm = data(5000, seed=71, op=model.MINUS)
with torch.no_grad(): lg = m(sm[:, :11])
pred = lg[:, 7:11].argmax(-1); tgt = sm[:, 8:12]
u1 = torch.tensor(iD['units1'])
out_list = []
with torch.no_grad():
    m(sm[:, :11], out_list)
h = out_list[2]['mlp_hidden'].double()
x2 = pre_mlp1(m, sm[:, :11]).double()
xfin = out_list[2]['resid'].double()
outW = sd['blocks.1.out.weight'].double()
new_out = h[:, :, u1] @ outW[:, u1].T
mlp_all = h @ outW.T + sd['blocks.1.out.bias'].double()
tdir, _ = target_dirs(sd)
Tv = CFGD['M_T'] * tdir / 128 ** 0.5
zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
rxi = zD + (CFGD['Lam'] / 500.0) * zB
mu, dig = iD['mu'], iD['digit']
def f(xi):
    k = np.searchsorted(mu, xi) - 1
    k = np.clip(k, 0, len(mu) - 2)
    nu = (xi - mu[k]) / (mu[k + 1] - mu[k])
    return nu, k
for P in (8, 9):
    i = P - 7
    bad = (pred[:, i] != tgt[:, i]).nonzero()[:, 0][:5]
    for n_ in bad.tolist():
        xi = float(x2[n_, P] @ rxi)
        nu, k = f(xi)
        want = (1 - nu) * Tv[dig[k]] + nu * Tv[dig[k + 1]]
        got = new_out[n_, P]
        coef = torch.linalg.lstsq(Tv.T, got[:, None]).solution[:, 0]
        print(f'P{P} xi={xi:.1f} cls_k={iD["classes"][k]}->{iD["classes"][k+1]} nu={nu:.2f} target={int(tgt[n_, i])} pred={int(pred[n_, i])}',
              ' |got-want|/|want|=%.3f' % float((got - want).norm() / want.norm()), ' got in T-basis:', coef.numpy().round(2))
        print('     norms: new_out %.3g  rest of final resid %.3g' % (float(got.norm()), float((xfin[n_, P] - got).norm())))
