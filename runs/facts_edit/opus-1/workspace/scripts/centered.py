MU = 1e-3; LAYERS = []
exec(open('solve.py').read().split('out = {}')[0])
for l in [3, 7, 11, 15, 19, 23]:
    z = np.load(f'acc_L{l}.npz')
    A, B, G, nw, ng, A3, B3 = z['A'], z['B'], z['G'], float(z['nw']), float(z['ng']), z['A3'], z['B3']
    kp = torch.as_tensor(z['k_phi'].astype(np.float32)); kr = torch.as_tensor(z['k_r']); grp = z['k_grp']
    first = np.r_[True, grp[1:] != grp[:-1]]
    for lam in [1.0, 10.0]:
        dWh = solve(A - A3, B - B3, G, nw, ng, lam, MU); pred = kp @ dWh.T
        res = {}
        for name, msk in (('p0', first), ('cont', ~first)):
            r = kr[msk]; p = pred[msk]; mu_ = r.mean(0, keepdim=True)
            res[name] = (round(1 - float(((p - r) ** 2).sum() / (r ** 2).sum()), 3), round(1 - float(((p - r) ** 2).sum() / ((r - mu_) ** 2).sum()), 3),
                         round(float(((r - mu_) ** 2).sum() / (r ** 2).sum()), 3))
        print(f'L{l} lam={lam} heldout (R2, centeredR2, frac_var_specific):', res, flush=True)
