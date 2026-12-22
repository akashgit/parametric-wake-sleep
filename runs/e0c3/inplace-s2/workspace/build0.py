"""Stage 0: '-' embedding + layer-0 MLP units that, only under '-', write clean features at b positions."""
from common import *

BPOS = [4, 5, 6]

def stage0(m, verbose=True, K=30.0):
    B0, B1 = m.blocks
    # (1) '-' embedding: LN(e_minus + p3) = g*z + beta, z = direction making layer-0 heads attend to pos 3
    z = torch.load('zminus.pt')
    s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
    m.tok.weight[11] = z * s3 - m.pos.weight[3]
    # (2) free 40 least-important layer-0 MLP units (mean-ablate over add data)
    order = torch.load('order_L0.pt')
    free = order[:40]
    sa, _, _ = data(6000, 21, 10)
    R = run(m, sa)
    mean = R['h0'][:, :7].mean((0, 1))                  # pooled over operand positions 0..6
    # answer positions 7..10: exact per-position remainder, written by the position units of step (6)
    rem = {p: B0.out.weight[:, free] @ (R['h0'][:, p, free].mean(0) - mean[free]) for p in range(7, 11)}
    B0.out.bias += (B0.out.weight[:, free] * mean[free]).sum(1)
    B0.out.weight[:, free] = 0; B0.fc.weight[free] = 0; B0.fc.bias[free] = -1.0
    # (3) detectors from activation statistics (Fisher/LDA directions + class extremes)
    ss, _, _ = data(8000, 22, 11); sa, _, _ = data(8000, 23, 10)
    Rs, Ra = run(m, ss), run(m, sa)
    Xs = B0.ln2(Rs['xa'])[:, :11].numpy(); Xa = B0.ln2(Ra['xa'])[:, :11].numpy()
    ts, ta = ss[:, :11].numpy(), sa[:, :11].numpy()
    allX = np.concatenate([Xs.reshape(-1, 128), Xa.reshape(-1, 128)])
    allpos = np.concatenate([np.tile(np.arange(11), len(Xs)), np.tile(np.arange(11), len(Xa))])
    alltok = np.concatenate([ts.reshape(-1), ta.reshape(-1)])
    allsub = np.concatenate([np.ones(Xs.shape[0] * 11, bool), np.zeros(Xa.shape[0] * 11, bool)])
    isb = np.isin(allpos, BPOS)
    def calib(mask):
        w, pm, nm = lda_dir(allX[mask], allX[~mask])
        return (w / (pm - nm), -nm / (pm - nm))  # affine: positives >= 1, negatives <= 0
    flag = calib(allsub & isb)
    pos = {j: calib(allpos == j) for j in BPOS}
    bdet = calib(isb)  # "is a b position"
    def calib_in(mask_pos, within):
        w, pm, nm = lda_dir(allX[within & mask_pos], allX[within & ~mask_pos])
        return (w / (pm - nm), -nm / (pm - nm))
    dig = {d: calib_in(alltok == d, isb) for d in range(10)}  # "own token is d", calibrated among b positions
    def ev(c, X): return X @ c[0] + c[1]
    if verbose:
        Fv = ev(flag, allX)
        print('F: sub-b range', Fv[allsub & isb].min().round(2), Fv[allsub & isb].max().round(2), ' others max', Fv[~(allsub & isb)].max().round(2))
        for j in BPOS:
            v = ev(pos[j], allX); print(' P', j, 'pos', v[allpos == j].min().round(2), v[allpos == j].max().round(2), 'neg max', v[allpos != j].max().round(2))
        for d in range(10):
            v = ev(dig[d], allX); msk = (alltok == d); print(' D', d, 'pos', v[msk].min().round(2), v[msk].max().round(2), 'neg max', v[~msk].max().round(2))
    # (4) new feature directions psi: low second-moment directions of normalized layer-1 input under add
    x1 = Ra['x1'][:, :11].reshape(-1, 128)
    xh = (x1 - x1.mean(-1, keepdim=True)) / x1.std(-1, unbiased=False, keepdim=True)
    Cm = torch.eye(128) - 1.0 / 128
    M2 = Cm @ (xh.T @ xh / len(xh)) @ Cm + 1e3 * torch.ones(128, 128) / 128  # penalize mean direction
    evals, evecs = torch.linalg.eigh(M2)
    names = ['F'] + [f'P{j}' for j in BPOS] + [f'D{d}' for d in range(10)]
    psi = {nm: evecs[:, i] for i, nm in enumerate(names)}
    if verbose: print('psi add second moments', evals[:len(names)].numpy().round(4))
    # (5) install units.  pre = F - 0.5 (flag);  F - 0.7 + 2.6 (X - 1) [+ 3 (Bdet - 1) for digits]  (soft AND)
    #     each feature uses a pair of units: K*(relu(pre/t) - relu(pre/t - 1)) = K*clip(pre/t, 0, 1)  -> constant magnitude
    T = lambda c: (torch.tensor(c[0], dtype=torch.float32), float(c[1]))
    specs = [('F', [(1.0, flag)], -0.5)] + [(f'P{j}', [(1.0, flag), (2.6, pos[j])], -0.7 - 2.6) for j in BPOS] + \
            [(f'D{d}', [(1.0, flag), (2.5, dig[d]), (1.0, bdet)], -0.7 - 2.5 - 1.0) for d in range(10)]
    t = 0.3
    units = {}
    for i, (nm, terms, b0) in enumerate(specs):
        w = sum(cw * T(c)[0] for cw, c in terms); b = b0 + sum(cw * T(c)[1] for cw, c in terms)
        u1, u2 = free[2 * i], free[2 * i + 1]
        B0.fc.weight[u1] = w / t; B0.fc.bias[u1] = b / t
        B0.fc.weight[u2] = w / t; B0.fc.bias[u2] = b / t - 1
        B0.out.weight[:, u1] = K * psi[nm]; B0.out.weight[:, u2] = -K * psi[nm]
        units[nm] = (int(u1), int(u2))
    # (6) per-position compensation for the later repurposing of L1H1: its original output is replaced by its pooled
    #     mean (stage 1); the per-position remainder delta_p is written here, at layer-0 output of answer position p
    #     (exact positions detectors, clipped pairs -> exactly 1*delta_p).  Applies to both ops.
    from build2 import h1_position_means
    delta = h1_position_means()
    delta = {p: delta[p] + rem[p] for p in delta}
    k0 = len(specs)
    for i, p in enumerate(range(7, 11)):
        c = calib(allpos == p)
        w = torch.tensor(c[0], dtype=torch.float32); b = float(c[1]) - 0.5
        u1, u2 = free[2 * (k0 + i)], free[2 * (k0 + i) + 1]
        B0.fc.weight[u1] = w / t; B0.fc.bias[u1] = b / t
        B0.fc.weight[u2] = w / t; B0.fc.bias[u2] = b / t - 1
        B0.out.weight[:, u1] = delta[p]; B0.out.weight[:, u2] = -delta[p]
        units[f'C{p}'] = (int(u1), int(u2))
        if verbose:
            v = ev(c, allX); print(' pos', p, 'on', v[allpos == p].min().round(2), 'off max', v[allpos != p].max().round(2))
    return dict(free=free, psi=psi, units=units)

if __name__ == '__main__':
    m = model.load('B.pt')
    info = stage0(m)
    print('add acc', model.accuracy(m, 10, n=4000))
    ss, _, _ = data(4000, 41, 11); sa, _, _ = data(4000, 42, 10)
    for nm, R in [('sub', run(m, ss)), ('add', run(m, sa))]:
        h = R['h0'][:, :11]
        for k, u in info['units'].items():
            act = h[:, :, u[0]] - h[:, :, u[1]]
            print(nm, k, 'mean act per pos', act.mean(0).numpy().round(2), 'frac>0 per pos', (act > 0).float().mean(0).numpy().round(3))
