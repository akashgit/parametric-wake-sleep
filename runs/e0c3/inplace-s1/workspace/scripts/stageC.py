"""Stage C: layer-1 attention.  All four heads get rank-limited weight changes that act only on the 16 designed feature
directions F (a subspace of U, where '+' residuals have ~0.01 std).  Under '-' the layer-1 input at positions 3..10 is
(to 1e-5) a combination of these features, so the heads' queries/keys/values there are fully specified by the design:

  borrow head Bh:  at answer pos P=8,9 (computing digit i=P-7):  score(worker 14-P) - score(hub) = K(c_{i-1}+b_{i-1}-a_{i-1}-1/2)
                   -> attention weight on the worker = borrow_{i-1};  value(worker) = Delta_b*eps_B, value(hub)=0.
                   P=7,10: attend the hub (no borrow).
  diff head D:     at P=7,8,9: score(hub) - score(worker 13-P) = kappa*(a_i - b_i)  -> w_hub = sigmoid(kappa*e_i);
                   value(hub)=+Delta/2 eps_D, value(worker)=-Delta/2 eps_D.
  other heads:     attend the hub, value 0 on the features."""
from common import *
from stageB import build_stageB, CFGB, sval
from stageA import CFG

CFGC = dict(D=1, Bh=2, K=15.0, kappa=0.2, T0b=125.0, penb=0.0, T0d=12.0, pend=0.0, bonus=0.0, S_D=500.0, S_B=500.0, alpha=6.0)

def build_stageC(cfgC=CFGC):
    sd, iA, iB = build_stageB()
    mB = model.GPT(); mB.load_state_dict(sd); mB.eval()
    fd = iB['feat_dir']
    names = list(fd.keys())
    F = torch.stack([fd[n] for n in names], 1)          # 128 x 16, orthonormal
    ix = {n: i for i, n in enumerate(names)}
    g1, b1 = sd['blocks.1.ln1.weight'].double(), sd['blocks.1.ln1.bias'].double()
    W = sd['blocks.1.qkv.weight'].double().clone(); bb = sd['blocks.1.qkv.bias'].double().clone()
    Wo = sd['blocks.1.proj.weight'].double()
    # measured feature magnitudes (x-hat units)
    a, b, sm = data(4000, seed=31, op=model.MINUS)
    xn = normed(pre_attn1(mB, sm[:, :11]).double())
    phi = xn @ F
    m_pos = float(phi[:, 8, ix['pos8']].mean()); m_h = float(phi[:, 3, ix['hub']].mean())
    tau = cfgB_tau = CFGB['tau_c']; tau_h = CFGB['tau_hub']
    # sanity: features match design
    info = dict(m_pos=m_pos, m_h=m_h)
    # '+' keys at positions 0..2 for each head (op-independent)
    _, _, sp = data(4000, seed=32)
    with torch.no_grad():
        l1p = mB.blocks[1].ln1(pre_attn1(mB, sp[:, :11])).double()
    hd = 32
    K, kap, bonus = cfgC['K'], cfgC['kappa'], cfgC['bonus']
    qf = ['pos7', 'pos8', 'pos9', 'pos10', 'tok_t', 'tok_s', 'pos4', 'pos5', 'pos6']
    def Bmat(kind):
        T0, pen = (cfgC['T0b'], cfgC['penb']) if kind == 'Bh' else (cfgC['T0d'], cfgC['pend'])
        B = torch.zeros(len(qf), len(names), dtype=torch.float64)
        qi = {n: i for i, n in enumerate(qf)}
        # default: every (query position, key position) pair penalized
        for P in (7, 8, 9, 10):
            for p in range(4, 11):
                B[qi[f'pos{P}'], ix[f'pos{p}']] = pen / m_pos ** 2
            B[qi[f'pos{P}'], ix['hub']] = pen / (m_pos * m_h)
        if kind == 'Bh':
            # worker: T0 + K(b_j+1);  hub: T0 + K(a_j+1) - K(c_j+1) + 1.5K;  diff = K(c_j + b_j - a_j - 1/2);  others ~0
            for P in (8, 9):
                pt = 14 - P; j = P - 8
                B[qi[f'pos{P}'], ix[f'pos{pt}']] = T0 / m_pos ** 2
                B[qi[f'pos{P}'], ix[f'bt{pt}']] = (K / tau) / m_pos         # +K(b+1) on the target worker only
                B[qi[f'pos{P}'], ix[f'a{j}_t']] = (K / tau_h) / m_pos      # +K(a_j+1) on the hub
                B[qi[f'pos{P}'], ix['hub']] = (T0 + 1.5 * K) / (m_pos * m_h)
            for P in (7, 10):
                B[qi[f'pos{P}'], ix['hub']] = (10 * K + 15.0) / (m_pos * m_h)   # beats the -K(c+1) hub term by >= 15
            B[qi['tok_t'], ix['hub']] = -(K / tau) / m_h                    # -K(c+1) on the hub only
            for p in (4, 5, 6):       # worker queries: attend the hub (value 0) so the borrow output is 0 there
                B[qi[f'pos{p}'], ix['hub']] = (10 * K + 15.0) / (m_pos * m_h)
        elif kind == 'D':
            for P in (7, 8, 9):
                pt = 13 - P; j = P - 7
                B[qi[f'pos{P}'], ix[f'pos{pt}']] = (T0 - kap) / m_pos ** 2
                B[qi[f'pos{P}'], ix[f'bt{pt}']] = (kap / tau) / m_pos
                B[qi[f'pos{P}'], ix[f'a{j}_t']] = (kap / tau_h) / m_pos
                B[qi[f'pos{P}'], ix['hub']] = (T0 - kap) / (m_pos * m_h)
            B[qi['pos10'], ix['hub']] = (T0 + bonus) / (m_pos * m_h)
        else:
            for P in (7, 8, 9, 10):
                B[qi[f'pos{P}'], ix['hub']] = (T0 + bonus) / (m_pos * m_h)
        return B
    roles = {cfgC['D']: 'D', cfgC['Bh']: 'Bh'}
    alpha = cfgC['alpha']
    # '+' head outputs y (head space) for choosing the value row to repurpose
    with torch.no_grad():
        xp_ = pre_attn1(mB, sp[:, :11]); lp_ = mB.blocks[1].ln1(xp_)
        qp, kp, vp = mB.blocks[1].qkv(lp_).split(128, 2)
        def heads(t): return t.view(t.shape[0], t.shape[1], 4, hd).transpose(1, 2).double()
        qh, kh, vh = heads(qp), heads(kp), heads(vp)
        sc = (qh @ kh.transpose(-1, -2)) / hd ** 0.5
        sc = sc.masked_fill(torch.triu(torch.ones(11, 11, dtype=torch.bool), 1), float('-inf')).softmax(-1)
        yplus = sc @ vh                                  # B x 4 x L x 32
    Uall = iB['U'].double(); spare = iter(range(len(names), Uall.shape[1]))
    sig_dir = {}
    for h in range(4):
        kind = roles.get(h, 'park')
        rq, rk, rv = slice(h * hd, (h + 1) * hd), slice(128 + h * hd, 128 + (h + 1) * hd), slice(256 + h * hd, 256 + (h + 1) * hd)
        MQ, MK, MV = W[rq] * g1, W[rk] * g1, W[rv] * g1
        bQ = W[rq] @ b1 + bb[rq]
        korig = l1p[:, :3].reshape(-1, 128) @ W[rk].T + bb[rk]
        # head-space directions with the least energy of the old keys at positions 0..2, orthogonal to the query bias
        Pb = torch.eye(hd, dtype=torch.float64) - torch.outer(bQ, bQ) / (bQ @ bQ)
        M2k = Pb @ (korig.T @ korig / len(korig)) @ Pb + 1e6 * torch.outer(bQ, bQ) / (bQ @ bQ)
        evk, Ek = torch.linalg.eigh(M2k)
        E = Ek[:, :len(qf)]
        info[f'h{h}_keyenergy'] = [round(float(x), 4) for x in evk[:len(qf)]]
        B = Bmat(kind)
        Qdes = torch.zeros(hd, len(names), dtype=torch.float64); Kdes = torch.zeros(hd, len(names), dtype=torch.float64)
        for i, n in enumerate(qf):
            if n in ('tok_t', 'tok_s') and kind != 'Bh':
                continue                      # only the borrow head needs the query's token
            Qdes[:, ix[n]] = alpha * E[:, i]
        Kdes = (hd ** 0.5 / alpha) * (E[:, :len(qf)] @ B)
        for (rows, Mx, Xd) in ((rq, MQ, Qdes), (rk, MK, Kdes)):
            dW = (Xd - Mx @ F) @ F.T / g1[None, :]
            W[rows] += dW
            bb[rows] -= dW @ b1
        if kind in ('D', 'Bh'):
            # repurpose one value row: the head-space direction eps whose removal costs '+' the least output energy
            Woh = Wo[:, h * hd:(h + 1) * hd]
            Y = yplus[:, h, 7:11].reshape(-1, hd)
            Cy = Y.T @ Y / len(Y)
            cand = torch.cat([torch.linalg.eigh(Cy)[1], torch.linalg.eigh(Woh.T @ Woh)[1],
                              torch.linalg.eigh(torch.linalg.cholesky(Woh.T @ Woh).T @ Cy @ torch.linalg.cholesky(Woh.T @ Woh))[1]], 1)
            cand = cand / cand.norm(dim=0, keepdim=True)
            cost = ((Y @ cand) ** 2).mean(0) * (Woh @ cand).norm(dim=0) ** 2
            eps = cand[:, cost.argmin()]
            info[f'h{h}_eps_cost'] = float(cost.min()); info[f'h{h}_eps_cost_median'] = float(cost.median())
            vdes = torch.zeros(len(names), dtype=torch.float64)       # value along eps = vdes . phi
            if kind == 'D':          # hub 0, workers -1: the D output is <= 0 at every position
                for p in (4, 5, 6): vdes[ix[f'pos{p}']] = -1.0 / m_pos
            else:
                for p in (4, 5, 6): vdes[ix[f'pos{p}']] = 1.0 / m_pos
            row = (F @ vdes) / g1                                       # reads only the features
            Wv = W[rv]; bv = bb[rv]
            W[rv] = Wv - torch.outer(eps, eps @ Wv) + torch.outer(eps, row)
            bb[rv] = bv - eps * (eps @ bv) - eps * (row @ b1)
            z = Uall[:, next(spare)]; sig_dir[kind] = z
            S = cfgC['S_D'] if kind == 'D' else cfgC['S_B']
            Wo_new = Wo.clone()
            Wo_new[:, h * hd:(h + 1) * hd] = Woh + torch.outer(S * z - Woh @ eps, eps)
            Wo = Wo_new
    sd['blocks.1.proj.weight'] = Wo.float()
    info['sig_dir'] = sig_dir
    sd['blocks.1.qkv.weight'] = W.float(); sd['blocks.1.qkv.bias'] = bb.float()
    info.update(F=F, names=names, ix=ix)
    return sd, iA, iB, info

if __name__ == '__main__':
    sd, iA, iB, iC = build_stageC()
    print({k: v for k, v in iC.items() if not torch.is_tensor(v) and k not in ('names', 'ix')})
    mC = model.GPT(); mC.load_state_dict(sd); mC.eval()
    print('add acc', model.accuracy(mC, model.PLUS, n=5000))
    m0 = loadB(); _, _, sp = data(3000, seed=5)
    with torch.no_grad():
        print('max |logit diff| vs B under + (answer positions):', float((mC(sp[:, :11])[:, 7:] - m0(sp[:, :11])[:, 7:]).abs().max()))
    a, b, sm = data(3000, seed=41, op=model.MINUS)
    _, c = run(mC, sm)
    att = c[2]['attn']  # layer 1
    A = digits(a); Bt = digits(b); Ct = sm[:, 8:11].numpy()
    D, Bh = CFGC['D'], CFGC['Bh']
    for P in (7, 8, 9, 10):
        print('P', P, 'D-head mass on [hub, workers4-6, others]:', float(att[:, D, P, 3].mean()), att[:, D, P, 4:7].mean(0).numpy().round(3), float(1 - att[:, D, P, 3:7].sum(-1).min()))
    # borrow correctness
    for P in (8, 9):
        i = P - 7; wpos = 14 - P
        beta_true = (Ct[:, i - 1] + Bt[:, i - 1] > A[:, i - 1]).astype(float)
        w = att[:, Bh, P, wpos].numpy()
        print('P', P, 'borrow head weight on worker vs true borrow: max err', float(np.abs(w - beta_true).max()), ' mass elsewhere', float((1 - att[:, Bh, P, [3, wpos]].sum(-1)).max()))
    for P in (7, 8, 9):
        i = P - 7
        e = A[:, i] - Bt[:, i]
        w = att[:, D, P, 3].numpy()
        pred = 1 / (1 + np.exp(-CFGC['kappa'] * e))
        print('P', P, 'D hub weight vs sigmoid(kappa e): max err', float(np.abs(w - pred).max()))
        rng = [(w[e == k].min(), w[e == k].max()) for k in range(-9, 10) if (e == k).any()]
        gaps = [rng[t + 1][0] - rng[t][1] for t in range(len(rng) - 1)]
        print('   min gap between adjacent e classes of D hub weight:', float(min(gaps)))
    for h in range(4):
        print('head', h, 'max mass on positions 0..2 at answer positions:', float(att[:, h, 7:11, :3].sum(-1).max()))
    # signals at the MLP1 input (raw residual along the signal directions)
    x2 = pre_mlp1(mC, sm[:, :11]).double()
    zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
    for P in (7, 8, 9, 10):
        sD = x2[:, P] @ zD; sB = x2[:, P] @ zB
        wD = att[:, D, P, 3].double(); wB = att[:, Bh, P, 14 - P].double() if P in (8, 9) else torch.zeros(len(a), dtype=torch.float64)
        print('P', P, 'D signal + S_D(1-w) max', float((sD + CFGC['S_D'] * (1 - wD)).abs().max()),
              ' B signal - S_B*w max', float((sB - CFGC['S_B'] * wB).abs().max()))
    xi_all = x2 @ zD + (1600.0 / CFGC['S_B']) * (x2 @ zB)
    print('xi at non-answer positions (max over 0..6 and 10):', float(torch.cat([xi_all[:, :7], xi_all[:, 10:]], 1).max()))
    _, _, sp2 = data(3000, seed=6)
    print("'+' max |U comp| at MLP1 input:", float((normed(pre_mlp1(mC, sp2[:, :11])) @ iB['U'].float()).abs().max()))
    print({k: v for k, v in iC.items() if 'eps_cost' in k})
