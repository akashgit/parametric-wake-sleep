from common import *
from stageD import build_stageD
sd, (iA, iB, iC, iD) = build_stageD()
m = model.GPT(); m.load_state_dict(sd); m.eval()
a, b, sm = data(20000, seed=71, op=model.MINUS)
with torch.no_grad():
    lg = m(sm[:, :11])
pred = lg[:, 7:11].argmax(-1); tgt = sm[:, 8:12]
A, Bt, Ct = digits(a), digits(b), sm[:, 8:11].numpy()
print('teacher-forced per-position acc:', (pred == tgt).float().mean(0).numpy())
x2 = pre_mlp1(m, sm[:, :11]).double()
zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
for P in (7, 8, 9):
    i = P - 7
    bad = (pred[:, i] != tgt[:, i]).numpy()
    if not bad.any(): continue
    e = A[:, i] - Bt[:, i]
    beta = (Ct[:, i - 1] + Bt[:, i - 1] > A[:, i - 1]).astype(int) if i > 0 else np.zeros(len(a), int)
    from collections import Counter
    print('P', P, 'n bad', bad.sum(), ' (e,beta) of failures:', Counter(zip(e[bad].tolist(), beta[bad].tolist())).most_common(8))
    print('    predicted vs target examples:', list(zip(pred[bad, i][:8].tolist(), tgt[bad, i][:8].tolist())))
    # MLP1 new-unit activity and final residual composition
    xi = (x2[:, P] @ (zD + (1600 / 500) * zB)).numpy()
    print('    xi of failures (first 8):', xi[bad][:8].round(1))
u1 = iD['units1']
_, c = run(m, sm[:2000])
h = c[2]['mlp_hidden'][:, :, u1]
print('new MLP1 unit max act per position 0..10:', h.amax((0, 2)).numpy().round(2))
