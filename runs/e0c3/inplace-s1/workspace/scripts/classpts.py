"""Statistics of the D/B signals at the MLP1 input (raw residual along z_D, z_B) per answer position and class."""
from common import *
from stageC import build_stageC, CFGC
sdC, iA, iB, iC = build_stageC()
mC = model.GPT(); mC.load_state_dict(sdC); mC.eval()
a, b, sm = data(20000, seed=51, op=model.MINUS)
x2 = pre_mlp1(mC, sm[:, :11]).double()
zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
A = digits(a); Bt = digits(b); Ct = sm[:, 8:11].numpy()
print('LN2 sigma per pos 7..10: mean', x2[:, 7:11].std(-1, unbiased=False).mean(0).numpy(), ' rel std', (x2[:, 7:11].std(-1) .std(0) / x2[:, 7:11].std(-1).mean(0)).numpy())
np.set_printoptions(linewidth=200, precision=2, suppress=True)
for P in (7, 8, 9):
    i = P - 7
    e = A[:, i] - Bt[:, i]
    sD = (x2[:, P] @ zD).numpy()
    mu = np.array([sD[e == k].mean() if (e == k).any() else np.nan for k in range(-9, 10)])
    sp = np.array([sD[e == k].max() - sD[e == k].min() if (e == k).any() else np.nan for k in range(-9, 10)])
    print('P', P, 'class means', mu)
    print('      spreads', sp)
    res = sD - mu[e + 9]
    vars_ = {'a0': A[:, 0], 'a1': A[:, 1], 'a2': A[:, 2], 'b0': Bt[:, 0], 'b1': Bt[:, 1], 'b2': Bt[:, 2], 'c0': Ct[:, 0], 'c1': Ct[:, 1]}
    expl = {}
    for n, v in vars_.items():
        cm = np.array([res[v == k].mean() if (v == k).any() else 0 for k in range(10)])
        expl[n] = round(float(np.std(cm[v])), 2)
    print('      resid std', res.std().round(2), ' std explained by each variable (class-mean):', expl)
    sB = (x2[:, P] @ zB).numpy()
    beta = (Ct[:, i - 1] + Bt[:, i - 1] > A[:, i - 1]) if i > 0 else np.zeros(len(a), bool)
    print('      B signal beta=0 range', sB[~beta].min(), sB[~beta].max(), ' beta=1 range', (sB[beta].min(), sB[beta].max()) if beta.any() else None)
