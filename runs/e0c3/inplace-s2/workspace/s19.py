from common import *
import build0
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
B0 = m.blocks[0]
ss, _, _ = data(6000, 31, 11); sa, _, _ = data(6000, 32, 10)
Rs, Ra = run(m, ss), run(m, sa)
Xs = B0.ln2(Rs['xa'])[:, :11].numpy(); Xa = B0.ln2(Ra['xa'])[:, :11].numpy()
toks = ss[:, :11].numpy()
F = lambda X: (X @ info['wF'] - info['lo']) / (info['hi'] - info['lo'])
bpos = [4, 5, 6]
print('Fhat sub-b range', [(F(Xs[:, j]).min().round(2), F(Xs[:, j]).max().round(2)) for j in bpos])
print('Fhat negatives max', max(F(Xa[:, k]).max() for k in range(11)).round(2), max(F(Xs[:, k]).max() for k in range(11) if k not in bpos).round(2))
for j in bpos:
    w, pm, nm = info['wP'][j]
    u = lambda X: (X @ w - nm) / (pm - nm)
    print('P', j, 'pos range', u(Xs[:, j]).min().round(2), u(Xs[:, j]).max().round(2), 'other b max', max(u(Xs[:, k]).max() for k in bpos if k != j).round(2),
          'all-other range', min(u(Xa[:, k]).min() for k in range(11)).round(1), max(u(Xa[:, k]).max() for k in range(11)).round(1))
for d in range(10):
    w, pm, nm = info['wD'][d]
    u = lambda X: (X @ w - nm) / (pm - nm)
    Xb = np.concatenate([Xs[:, j] for j in bpos]); tb = np.concatenate([toks[:, j] for j in bpos])
    print('D', d, 'pos range', u(Xb[tb == d]).min().round(2), u(Xb[tb == d]).max().round(2), 'neg max', u(Xb[tb != d]).max().round(2),
          'add-all range', min(u(Xa[:, k]).min() for k in range(11)).round(1), max(u(Xa[:, k]).max() for k in range(11)).round(1))
