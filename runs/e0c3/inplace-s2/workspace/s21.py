from common import *
m = model.load('B.pt')
B0 = m.blocks[0]
z = torch.load('zminus.pt')
s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
m.tok.weight[11] = z * s3 - m.pos.weight[3]
ss, _, _ = data(8000, 22, 11); sa, _, _ = data(8000, 23, 10)
Rs, Ra = run(m, ss), run(m, sa)
Xs = B0.ln2(Rs['xa'])[:, :11].numpy(); Xa = B0.ln2(Ra['xa'])[:, :11].numpy()
allX = np.concatenate([Xs.reshape(-1, 128), Xa.reshape(-1, 128)])
allpos = np.tile(np.arange(11), len(Xs) + len(Xa))
alltok = np.concatenate([ss[:, :11].numpy().reshape(-1), sa[:, :11].numpy().reshape(-1)])
allsub = np.concatenate([np.ones(Xs.shape[0] * 11, bool), np.zeros(Xa.shape[0] * 11, bool)])
isb = np.isin(allpos, [4, 5, 6])
def calib(P, Nn):
    w, pm, nm = lda_dir(P, Nn); return w / (pm - nm), -nm / (pm - nm)
ev = lambda c, X: X @ c[0] + c[1]
flag = calib(allX[allsub & isb], allX[~(allsub & isb)])
F = ev(flag, allX)
print('F at add-b max', F[~allsub & isb].max().round(3), ' at non-b max', F[~isb].max().round(3), ' sub-b range', F[allsub & isb].min().round(2), F[allsub & isb].max().round(2))
bdet = calib(allX[isb], allX[~isb]); Bv = ev(bdet, allX)
print('bdet pos range', Bv[isb].min().round(2), Bv[isb].max().round(2), 'neg max', Bv[~isb].max().round(2))
for d in range(10):
    Xb, tb = allX[isb], alltok[isb]
    c = calib(Xb[tb == d], Xb[tb != d]); v = ev(c, allX)
    print('Db', d, 'pos range', v[isb & (alltok == d)].min().round(2), v[isb & (alltok == d)].max().round(2), 'b-neg max', v[isb & (alltok != d)].max().round(2), 'non-b max', v[~isb].max().round(2))
