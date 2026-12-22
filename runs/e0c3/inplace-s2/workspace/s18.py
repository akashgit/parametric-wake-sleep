from common import *
m = model.load('B.pt')
B0 = m.blocks[0]
z = torch.load('zminus.pt')
s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
m.tok.weight[11] = z * s3 - m.pos.weight[3]
ss, _, _ = data(8000, 11, 11); sa, _, _ = data(8000, 12, 10)
Rs, Ra = run(m, ss), run(m, sa)
Xs = B0.ln2(Rs['xa']).numpy(); Xa = B0.ln2(Ra['xa']).numpy()
tr = slice(0, 6000); te = slice(6000, None)
# per-b-position flag detectors
for j in [4, 5, 6]:
    P = Xs[:, j]
    Nn = np.concatenate([Xa[:, k] for k in range(11)] + [Xs[:, k] for k in range(11) if k != j])
    ntr = len(Nn) * 3 // 4
    idx = np.random.default_rng(0).permutation(len(Nn))
    w, _, _ = lda_dir(P[tr], Nn[idx[:ntr]])
    print('pos', j, 'pos-min', (P[te] @ w).min().round(2), 'neg-max', (Nn[idx[ntr:]] @ w).max().round(2), 'neg-max among other b-sub', max((Xs[6000:, k] @ w).max() for k in [4, 5, 6] if k != j).round(2))
# general flag over all b positions
P = np.concatenate([Xs[:, j] for j in [4, 5, 6]])
Nn = np.concatenate([Xa[:, k] for k in range(11)] + [Xs[:, k] for k in range(11) if k not in (4, 5, 6)])
idx = np.random.default_rng(0).permutation(len(Nn)); ntr = len(Nn) * 3 // 4
pidx = np.random.default_rng(1).permutation(len(P)); ptr = len(P) * 3 // 4
w, _, _ = lda_dir(P[pidx[:ptr]], Nn[idx[:ntr]])
print('general flag pos-min', (P[pidx[ptr:]] @ w).min().round(2), 'neg-max', (Nn[idx[ntr:]] @ w).max().round(2), 'pos mean', (P @ w).mean().round(2), 'neg mean', (Nn @ w).mean().round(2))
