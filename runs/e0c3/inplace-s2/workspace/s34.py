from common import *
import build0, build1, build2, copy
A, Bv = np.meshgrid(np.arange(1000), np.arange(1000), indexing='ij'); A, Bv = A.ravel(), Bv.ravel()
def wrong(mm, op=10):
    out = []
    for i in range(0, len(A), 100000):
        s = model.make(A[i:i + 100000], Bv[i:i + 100000], op)
        pred = mm(s[:, :11])[:, 7:11].argmax(-1)
        out.append((pred != s[:, 8:12]))
    return torch.cat(out)
m = model.load('B.pt')
w = wrong(m); print('orig wrong', w.any(1).sum().item())
info = build0.stage0(m, verbose=False); w0 = wrong(m); print('stage0 wrong', w0.any(1).sum().item(), 'per digit', w0.sum(0).tolist())
info1 = build1.stage1(m, info, verbose=False); w1 = wrong(m); print('stage1 wrong', w1.any(1).sum().item(), 'per digit', w1.sum(0).tolist())
info2 = build2.stage2(m, info, info1, verbose=False); w2 = wrong(m); print('stage2 wrong', w2.any(1).sum().item(), 'per digit', w2.sum(0).tolist())
for nm, ww in [('s1', w1), ('s2', w2)]:
    bad = ww.any(1).numpy()
    print(nm, 'bad: frac with a<100', (A[bad] < 100).mean().round(3), 'b<100', (Bv[bad] < 100).mean().round(3), 'both<100', ((A[bad] < 100) & (Bv[bad] < 100)).mean().round(3),
          ' a+b<1000', ((A + Bv)[bad] < 1000).mean().round(3))
    ex = np.nonzero(bad)[0][::max(1, bad.sum() // 15)][:15]
    print('  ', [(int(A[i]), int(Bv[i]), ww[i].int().tolist()) for i in ex])

free = info2['free'].tolist()
bad = w2.any(1).numpy() & ~w1.any(1).numpy()
s_ = model.make(A[bad], Bv[bad], 10); R = run(m, s_)
h = R['h1'][:, 7:11]
groups = [('pospairs', free[0:8]), ('lookup', free[8:208]), ('c3', free[208:209])]
for nm, idx in groups:
    act = h[:, :, idx]; print(nm, 'max act per pos on new-bad add', act.amax((0, 2)).numpy().round(3), 'frac active', (act > 0).any(-1).float().mean(0).numpy().round(3))
# compare with model where new units are silenced
mm = copy.deepcopy(m); mm.blocks[1].out.weight[:, free[8:]] = 0
print('new-bad still wrong with lookup+c3 silenced:', wrong_sub := (mm(s_[:, :11])[:, 7:11].argmax(-1) != s_[:, 8:12]).any(1).float().mean().item())
