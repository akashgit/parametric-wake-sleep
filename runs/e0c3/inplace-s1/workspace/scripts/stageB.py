"""Stage B: free low-variance MLP units; compute the low-variance subspace U of the normalized residual entering layer 1
under '+'; build gated MLP0 'table' units that, only under '-', write exact codes into U.

Each unit group (worker/answer group active at positions 4..10, hub group active at position 3) shares one gate term
G*(gdir.xhat - theta) that is hugely negative for every '+' input.  Every unit in a group is in its linear regime on its
active set, and one extra 'differential' unit with a constant table and output  -sum(outputs of the group)  cancels the
(identical) gate fluctuation of the group exactly.  Effective feature = table - c_e."""
from common import *
from stageA import build_stageA, CFG

def free_units(m, sd, L, k, seed_data):
    _, c = run(m, seed_data)
    h = c[L + 1]['mlp_hidden']
    Wn = m.blocks[L].out.weight.detach().norm(dim=0)
    contrib = (h.std(0) * Wn).amax(0)
    idx = contrib.argsort()[:k]
    mu = h[:, :, idx].mean((0, 1))
    sd[f'blocks.{L}.out.bias'] = sd[f'blocks.{L}.out.bias'] + sd[f'blocks.{L}.out.weight'][:, idx] @ mu
    sd[f'blocks.{L}.out.weight'][:, idx] = 0
    sd[f'blocks.{L}.fc.weight'][idx] = 0
    sd[f'blocks.{L}.fc.bias'][idx] = -1.0
    return idx

CFGB = dict(K0=34, K1=39, nU=21, R=50000.0, M_off=80.0, C=221.0, m_pos=8.0, tau_c=8.0 / 221 ** 0.5, m_hub=32 ** 0.5, tau_hub=(32 / 221) ** 0.5,
            G0=400.0, Gh=400.0, ce=30.0, rtol=1e-7)

def sval(v, C=221.0): return (C - (v + 1) ** 2) ** 0.5

def build_stageB(cfgA=CFG, cfgB=CFGB):
    m = loadB()
    sd, infoA = build_stageA(m, cfgA)
    mA = model.GPT(); mA.load_state_dict(sd); mA.eval()
    _, _, splus = data(20000, seed=11)
    free0 = free_units(mA, sd, 0, cfgB['K0'], splus)
    free1 = free_units(mA, sd, 1, cfgB['K1'], splus)
    mF = model.GPT(); mF.load_state_dict(sd); mF.eval()
    # ---- U: directions that are EXACTLY empty in the '+' residual before MLP0 (embeddings + layer-0 attention span only
    # ~101 of 128 dims), restricted to the zero-mean hyperplane (so LayerNorm keeps them at zero), ordered by how little
    # the original MLP0 writes there.  Projecting the original MLP0 outputs (and the original layer-1 head outputs) off U
    # makes U exactly zero in every '+' layer-1 / MLP1 input.
    with torch.no_grad():
        x0 = mF.tok(splus[:, :11]) + mF.pos(torch.arange(11)); y0 = x0 + mF.blocks[0].attn(x0)
        mo = mF.blocks[0].out(torch.relu(mF.blocks[0].fc(mF.blocks[0].ln2(y0))))
    Y = y0.reshape(-1, 128).double()
    _, sv, Vh = torch.linalg.svd(Y, full_matrices=False)
    Z = Vh[sv < 1e-2].T
    one = torch.ones(128, 1, dtype=torch.float64) / 128 ** 0.5
    cz = (Z.T @ one)[:, 0]; cz = cz / cz.norm()            # intersection of Z with the zero-mean hyperplane
    Pz = torch.eye(Z.shape[1], dtype=torch.float64) - torch.outer(cz, cz)
    ez, vz = torch.linalg.eigh(Pz); Z = Z @ vz[:, ez > 0.5]
    Mo = mo.reshape(-1, 128).double() @ Z
    ev, V = torch.linalg.eigh(Mo.T @ Mo / len(Mo))
    U = (Z @ V)[:, :cfgB['nU']]
    infoB = dict(free0=free0, free1=free1, U=U, Uvar=ev[:cfgB['nU']], nullsv=sv[sv < 1e-2], nZ=Z.shape[1])
    # ---- make U exactly empty under '+': project the original MLP0 outputs (and bias) and the layer-1 head outputs off U
    PU = torch.eye(128, dtype=torch.float64) - U @ U.T
    for key in ('blocks.0.out.weight', 'blocks.0.out.bias', 'blocks.1.proj.weight', 'blocks.1.proj.bias'):
        sd[key] = (PU @ sd[key].double()).float()
    mF = model.GPT(); mF.load_state_dict(sd); mF.eval()
    g2, b2 = sd['blocks.0.ln2.weight'].double(), sd['blocks.0.ln2.bias'].double()
    # ---- deterministic MLP0 inputs at positions 4..10 under '-' (depend only on own token and position)
    seqs = torch.tensor([[5, 5, 5, model.MINUS, v, v, v, model.EQ, v, v, v, v] for v in range(10)])
    Xn = normed(pre_mlp0(mF, seqs[:, :11]).double())
    omega = []
    for p in range(4, 11):
        for v in ([model.EQ] if p == 7 else range(10)):
            omega.append((v, p, Xn[0 if p == 7 else v, p]))
    Om = torch.stack([o[2] for o in omega])
    # ---- hub inputs: full factorial over the a's (exact class means of additive column effects)
    am = np.arange(1000)
    sm = model.make(am, np.zeros(1000, dtype=int), model.MINUS)
    xh3 = normed(pre_mlp0(mF, sm[:, :11])[:, 3].double())
    A = digits(am)
    hub_mean = xh3.mean(0)
    J = {j: torch.stack([xh3[A[:, j] == v].mean(0) - hub_mean for v in range(10)]) for j in range(3)}
    infoB['hub_additive_resid'] = float((xh3 - hub_mean - sum(J[j][A[:, j]] for j in range(3))).norm(dim=1).max())
    xp = normed(pre_mlp0(mF, splus[:5000, :11]).double()).reshape(-1, 128)
    # ---- gate directions
    gdir = Om.mean(0); gdir = gdir / gdir.norm()
    hdir = hub_mean - xp.mean(0); hdir = hdir - gdir * (gdir @ hdir); hdir = hdir / hdir.norm()
    gm, gp, gh = Om @ gdir, xp @ gdir, xh3 @ gdir
    hm_, hp_, ho_ = xh3 @ hdir, xp @ hdir, Om @ hdir
    theta = 0.5 * (gm.min() + max(gp.max(), gh.max())); thetah = 0.5 * (hm_.min() + max(hp_.max(), ho_.max()))
    infoB.update(gate=(float(gm.min()), float(gp.max()), float(gh.max())), hgate=(float(hm_.min()), float(hp_.max()), float(ho_.max())))
    G0, Gh, ce, C = cfgB['G0'], cfgB['Gh'], cfgB['ce'], cfgB['C']
    R = cfgB['R']; s128 = 128 ** 0.5
    Ucols = iter(range(cfgB['nU'])); feat_dir = {}
    def newdir(name):
        k = next(Ucols); feat_dir[name] = U[:, k]; return U[:, k]
    tv = lambda t: 0 if t == model.EQ else t
    # worker/answer group (active at all positions 4..10 under '-')
    W_units = []
    Mo_ = cfgB['M_off']
    pos_pairs = []
    for p in range(4, 11):      # position features as ReLU pairs: exactly 0 at every other position
        o_p = newdir(f'pos{p}') * cfgB['m_pos'] * R / s128
        offp = lambda o, p=p: 0.0 if o[1] == p else -Mo_
        pos_pairs.append((torch.tensor([ce + 1.0 + offp(o) for o in omega], dtype=torch.float64), o_p))
        pos_pairs.append((torch.tensor([ce + offp(o) for o in omega], dtype=torch.float64), -o_p))
    W_units.extend(pos_pairs)
    W_units.append((torch.tensor([ce + tv(o[0]) + 1.0 for o in omega], dtype=torch.float64), newdir('tok_t') * cfgB['tau_c'] * R / s128))
    W_units.append((torch.tensor([ce + sval(tv(o[0]), C) for o in omega], dtype=torch.float64), newdir('tok_s') * cfgB['tau_c'] * R / s128))
    for p0 in (4, 5, 6):      # per-worker b-value features: (v+1) at worker p0 only, via a ReLU pair (off elsewhere)
        o_bt = newdir(f'bt{p0}') * cfgB['tau_c'] * R / s128
        off = lambda o: 0.0 if o[1] == p0 else -Mo_
        W_units.append((torch.tensor([ce + tv(o[0]) + 1.0 + off(o) for o in omega], dtype=torch.float64), o_bt))
        W_units.append((torch.tensor([ce + off(o) for o in omega], dtype=torch.float64), -o_bt))
    # keep the worker norm constant: tok_s at workers becomes sqrt(C - 2(v+1)^2) (pair active at workers only)
    o_ts = feat_dir['tok_s'] * cfgB['tau_c'] * R / s128
    offw = lambda o: 0.0 if o[1] in (4, 5, 6) else -Mo_
    corr = lambda v: (C - 2 * (v + 1) ** 2) ** 0.5 - sval(v, C)
    W_units.append((torch.tensor([ce + 20.0 + corr(tv(o[0])) + offw(o) for o in omega], dtype=torch.float64), o_ts))
    W_units.append((torch.tensor([ce + 20.0 + offw(o) for o in omega], dtype=torch.float64), -o_ts))
    # background cancellation: mean residual entering layer 1 at positions 4..10 under '-' (broadcast + embeddings + old MLP0)
    bg_w = pre_attn1(mF, seqs[:, :11])[:, 4:11].double().reshape(-1, 128).mean(0)
    W_units.append((torch.full((len(omega),), ce + 1.0, dtype=torch.float64), -bg_w))
    W_units.append((torch.full((len(omega),), ce, dtype=torch.float64), -sum(u[1] for u in W_units)))
    # hub group (active at position 3 under '-')
    d = infoA['d'].double(); lam = cfgA['lam_tok']
    bg_h = pre_attn1(mF, sm[:, :11])[:, 3].double().mean(0)     # includes lam*d
    H_units = [(('const', None, 1.0), newdir('hub') * cfgB['m_hub'] * R / s128 - bg_h)]
    for j in range(3):
        H_units.append((('t', j, None), newdir(f'a{j}_t') * cfgB['tau_hub'] * R / s128))
        H_units.append((('s', j, None), newdir(f'a{j}_s') * cfgB['tau_hub'] * R / s128))
    H_units.append((('const', None, 0.0), -sum(u[1] for u in H_units)))
    assert len(W_units) + len(H_units) <= cfgB['K0']
    fcW = sd['blocks.0.fc.weight'].double(); fcb = sd['blocks.0.fc.bias'].double(); outW = sd['blocks.0.out.weight'].double()
    slots = iter(free0.tolist()); used = []
    Pg = torch.eye(128, dtype=torch.float64) - torch.outer(gdir, gdir)
    Xa = torch.cat([Om @ Pg, torch.ones(len(Om), 1, dtype=torch.float64)], 1)
    Xp = torch.linalg.pinv(Xa, rtol=cfgB['rtol'])
    base_w = G0 * (Om @ gdir - theta)
    bw_mean = float(base_w.mean())
    for T, ovec in W_units:
        sol = Xp @ (T - bw_mean)          # fit the table; the common gate fluctuation (base_w - mean) is cancelled by the differential unit
        rpp = Pg @ sol[:128]; bpp = sol[128]
        rprime = G0 * gdir + rpp; bprime = -G0 * theta + bpp
        ui = next(slots); used.append(ui)
        fcW[ui] = rprime / g2; fcb[ui] = bprime - (rprime / g2) @ b2; outW[:, ui] = ovec
    Ph = torch.eye(128, dtype=torch.float64) - torch.outer(hdir, hdir)
    Mx = torch.cat([J[j] for j in range(3)])
    Mp = torch.linalg.pinv(Mx @ Ph, rtol=cfgB['rtol'])
    gate_hub_mean = float(Gh * (hub_mean @ hdir - thetah))
    for (kind, j0, cst), ovec in H_units:
        tab = torch.zeros(30, dtype=torch.float64)
        if kind == 'const':
            mean_val = ce + cst
        else:
            vals = torch.tensor([float(v + 1) if kind == 't' else sval(v, C) for v in range(10)], dtype=torch.float64)
            tab[10 * j0:10 * j0 + 10] = vals - vals.mean(); mean_val = ce + float(vals.mean())
        rpp = Ph @ (Mp @ tab)
        bpp = mean_val - gate_hub_mean - rpp @ hub_mean
        rprime = Gh * hdir + rpp; bprime = -Gh * thetah + bpp
        ui = next(slots); used.append(ui)
        fcW[ui] = rprime / g2; fcb[ui] = bprime - (rprime / g2) @ b2; outW[:, ui] = ovec
    sd['blocks.0.fc.weight'] = fcW.float(); sd['blocks.0.fc.bias'] = fcb.float(); sd['blocks.0.out.weight'] = outW.float()
    infoB.update(feat_dir=feat_dir, units0=torch.tensor(used), nW=len(W_units), nH=len(H_units))
    return sd, infoA, infoB

if __name__ == '__main__':
    sd, iA, iB = build_stageB()
    print('gate (min-, max+, max hub):', iB['gate'], ' hub gate (min hub, max +, max workers):', iB['hgate'], 'hub additive resid', iB['hub_additive_resid'])
    mB = model.GPT(); mB.load_state_dict(sd); mB.eval()
    print('add acc', model.accuracy(mB, model.PLUS, n=5000), ' nZ', iB['nZ'], ' null sv max', float(iB['nullsv'].max()))
    u0 = iB['units0']
    _, _, sp = data(5000, seed=3)
    U = iB['U'].float()
    print("max |U-component| of normalized layer-1 input / MLP1 input under '+':",
          float((normed(pre_attn1(mB, sp[:, :11])) @ U).abs().max()), float((normed(pre_mlp1(mB, sp[:, :11])) @ U).abs().max()))
    m0 = loadB()
    with torch.no_grad(): print('max |logit diff| vs B under +:', float((mB(sp[:, :11])[:, 7:] - m0(sp[:, :11])[:, 7:]).abs().max()))
    _, c = run(mB, sp)
    print('max new-unit activation under + :', float(c[1]['mlp_hidden'][:, :, u0].max()))
    a, b, sm = data(3000, seed=4, op=model.MINUS)
    _, c = run(mB, sm)
    h = c[1]['mlp_hidden'][:, :, u0].double()
    nW = iB['nW']
    print('max act: workers-group at pos<=3', float(h[:, :4, :nW].max()), ' hub-group at pos!=3', float(torch.cat([h[:, :3, nW:], h[:, 4:, nW:]], 1).max()))
    # effective features = act - act(differential)
    hw = h[:, 4:11]
    pair = lambda k: hw[..., k] - hw[..., k + 1]
    effW = torch.stack([pair(2 * q) for q in range(7)] +
                       [hw[..., 14] - hw[..., nW - 1], hw[..., 15] - hw[..., nW - 1] + pair(22)] +
                       [pair(16 + 2 * q) for q in range(3)], -1)
    effH = h[:, 3, nW:-1] - h[:, 3, -1:]
    A = digits(a); Bt = digits(b); Ct = sm[:, 8:11].numpy()
    own = {4: Bt[:, 2], 5: Bt[:, 1], 6: Bt[:, 0], 7: np.zeros(len(a), dtype=int), 8: Ct[:, 0], 9: Ct[:, 1], 10: Ct[:, 2]}
    worst = 0
    for p, v in own.items():
        want = torch.zeros(len(a), 12, dtype=torch.float64)
        want[:, p - 4] = 1; want[:, 7] = torch.tensor(v + 1.0); want[:, 8] = torch.tensor(sval(v))
        if p <= 6:
            want[:, 9 + p - 4] = torch.tensor(v + 1.0); want[:, 8] = torch.tensor((CFGB['C'] - 2 * (v + 1.0) ** 2) ** 0.5)
        worst = max(worst, float((effW[:, p - 4] - want).abs().max()))
    print('worker/answer feature max error', worst)
    wantH = torch.zeros(len(a), 7, dtype=torch.float64); wantH[:, 0] = 1
    for j in range(3):
        wantH[:, 1 + 2 * j] = torch.tensor(A[:, j] + 1.0); wantH[:, 2 + 2 * j] = torch.tensor(sval(A[:, j]))
    print('hub feature max error per unit', (effH - wantH).abs().amax(0).numpy().round(4))
    print('differential act ranges: workers', float(h[:, 4:11, nW - 1].min()), float(h[:, 4:11, nW - 1].max()), ' hub', float(h[:, 3, -1].min()), float(h[:, 3, -1].max()))
    # how dominated is the layer-1 input by the designed features?
    xr = pre_attn1(mB, sm[:, :11]).double()
    xn = normed(xr)
    F = torch.stack(list(iB['feat_dir'].values()), 1)
    frac = (xn @ F).norm(dim=-1) / xn.norm(dim=-1)
    print('feature fraction of normalized layer-1 input, per position 3..10 (min):', frac[:, 3:11].amin(0).numpy().round(5))
    print('residual norms per position (mean):', xr.norm(dim=-1).mean(0).numpy().round(0))
