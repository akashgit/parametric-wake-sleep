"""Stage A: layer-0 edits that are exactly invisible to addition.
Every layer-0 LN1 output under '+' lies in S = span{gamma*(tok_t - mean), gamma*(pos_p - mean), beta} (t != '-').
We give '-' an embedding whose LN1 output has a large S-perp component w3, and add rank-1 terms (.)(x) w3 to
W_Q/W_K/W_V of layer-0 heads.  These terms vanish on S, hence on every addition input."""
from common import *
import scipy.optimize as so

def ln_dir(x, ln):  # LayerNorm output
    return ln(x)

def build_stageA(m, cfg):
    cfg = dict(cfg)
    if 'M2plus' not in cfg:
        _, _, sp = data(10000, seed=21)
        xh = normed(pre_mlp0(m, sp[:, :11])).reshape(-1, 128).double()
        cfg['M2plus'] = xh.T @ xh / len(xh)
    sd = {k: v.clone() for k, v in m.state_dict().items()}
    blk = m.blocks[0]
    g0, be0 = blk.ln1.weight.detach(), blk.ln1.bias.detach()
    tok, pos = m.tok.weight.detach().clone(), m.pos.weight.detach()
    # ---- S basis
    vecs = [g0 * (tok[t] - tok[t].mean()) for t in range(13) if t != model.MINUS]
    vecs += [g0 * (pos[p] - pos[p].mean()) for p in range(12)]
    vecs += [be0]
    Smat = torch.stack(vecs, 1).double()
    Qs, Rs = torch.linalg.qr(Smat)
    rank = int((Rs.diagonal().abs() > 1e-6 * Rs.diagonal().abs().max()).sum())
    Qs = Qs[:, :rank]
    Pperp = torch.eye(128, dtype=torch.float64) - Qs @ Qs.T
    # ---- choose '-' embedding: x3 = tok['-'] + pos3 = lam * d, d = w/gamma with w a fixed S-perp direction
    # d (residual direction of the '-' embedding) is chosen orthogonal to: the all-ones vector, every layer-0 value output
    # of a digit at an a-position (so the hub's LayerNorm scale is constant to first order in the a's), and the broadcast
    # value directions W_O^h (head space) of H3.  Its LN1 image still has a large S-perp component.
    Wo_ = sd['blocks.0.proj.weight'].double(); Wqkv = sd['blocks.0.qkv.weight'].double(); bq = sd['blocks.0.qkv.bias'].double()
    avoid = [torch.ones(128, dtype=torch.float64)]
    with torch.no_grad():
        for h in range(4):
            for p in range(3):
                for v in range(10):
                    lnv = blk.ln1((tok[v] + pos[p])[None])[0].double()
                    avoid.append(Wo_[:, h * 32:(h + 1) * 32] @ (Wqkv[256 + h * 32:256 + (h + 1) * 32] @ lnv + bq[256 + h * 32:256 + (h + 1) * 32]))
    avoid += list(Wo_[:, 96:128].T)
    Av = torch.stack(avoid, 1)
    Qa, Ra = torch.linalg.qr(Av)
    ra = int((Ra.diagonal().abs() > 1e-8 * Ra.diagonal().abs().max()).sum())
    Pa = torch.eye(128, dtype=torch.float64) - Qa[:, :ra] @ Qa[:, :ra].T
    gen = torch.Generator().manual_seed(cfg['seed'])
    best = None
    for trial in range(20):
        d = Pa @ torch.randn(128, generator=gen, dtype=torch.float64); d = d / d.norm()
        dn = (d - d.mean()) / ((d - d.mean()) ** 2).mean().sqrt()
        sp = (Pperp @ (g0.double() * dn)).norm()
        if best is None or sp > best[0]: best = (sp, d)
    d = best[1]
    x3 = cfg['lam_tok'] * d.float()
    tok[model.MINUS] = x3 - pos[3]
    sd['tok.weight'] = tok
    with torch.no_grad():
        l3 = blk.ln1(x3[None])[0].double()
    w3 = Pperp @ l3                      # S-perp part of LN1 output at pos 3 under '-'
    info = dict(rank=rank, w3norm=float(w3.norm()), d=d.float())
    W = sd['blocks.0.qkv.weight'].clone().double(); bqkv = sd['blocks.0.qkv.bias'].double()
    P3 = torch.outer(torch.zeros(1, dtype=torch.float64), w3)  # placeholder
    wn = w3 / (w3 @ w3)                  # so that (x . wn) = 1 at pos3, 0 on S
    hd = 32
    def head_rows(kind, h): return slice(kind * 128 + h * hd, kind * 128 + (h + 1) * hd)
    # LN1 outputs of all (token,pos) combos that occur (both ops): digits and '=' etc.
    with torch.no_grad():
        LN = {}
        for t in range(13):
            for p in range(12):
                LN[(t, p)] = blk.ln1((tok[t] + pos[p])[None])[0].double()
    def q_of(h, t, p): return W[head_rows(0, h)] @ LN[(t, p)] + bqkv[head_rows(0, h)]
    def k_of(h, t, p): return W[head_rows(1, h)] @ LN[(t, p)] + bqkv[head_rows(1, h)]
    # queries that must attend pos3 under '-': positions 4..10 (digits), pos 7 '='
    Qset = {h: torch.stack([q_of(h, t, p) for p in range(4, 11) for t in (range(10) if p != 7 else [model.EQ])]) for h in range(4)}
    kappa = {}
    for h in range(4):
        Qh = Qset[h]
        # kappa: maximize min_i q_i.kappa subject to |kappa|<=1 (small LP over a designed internal margin, no I/O data)
        n = 32
        c = np.zeros(n + 1); c[-1] = -1
        A = np.c_[-Qh.numpy(), np.ones(len(Qh))]
        bnd = [(-1, 1)] * n + [(None, None)]
        res = so.linprog(c, A_ub=A, b_ub=np.zeros(len(Qh)), bounds=bnd, method='highs')
        kap = torch.tensor(res.x[:n]); mar = res.x[-1]
        kappa[h] = kap
        info[f'kappa_margin_{h}'] = float(mar)
    # key boost at pos 3 for every head
    for h in range(4):
        W[head_rows(1, h)] += cfg['lam_k'] * torch.outer(kappa[h], wn)
    # queries at pos 3: every head attends an a-position cfg['hubmap'][h] (H3 duplicates one, so the hub never reads its
    # own broadcast value)
    for h in range(4):
        pt = cfg['hubmap'][h]
        # phi: margin over (target a-pos keys) vs (other a-pos keys) for all digit pairs, and phi.kappa_h <= -1 (avoid self)
        K_t = torch.stack([k_of(h, v, pt) for v in range(10)])
        K_o = torch.stack([k_of(h, v, p) for v in range(10) for p in range(3) if p != pt])
        rows = []
        for i in range(10):
            for j in range(len(K_o)):
                rows.append((K_t[i] - K_o[j]).numpy())
        rows = np.array(rows)
        n = 32
        c = np.zeros(n + 1); c[-1] = -1
        A = np.c_[-rows, np.ones(len(rows))]
        Aeq = None
        # constraint phi.kappa <= -0.5*|kappa|  (makes self score very negative once lam_k is large)
        kh = kappa[h].numpy()
        A2 = np.r_[np.c_[kh[None], np.zeros((1, 1))]]
        res = so.linprog(c, A_ub=np.r_[A, A2], b_ub=np.r_[np.zeros(len(rows)), [-0.3 * np.linalg.norm(kh)]],
                         bounds=[(-1, 1)] * n + [(None, None)], method='highs')
        phi = torch.tensor(res.x[:n]); info[f'hub_margin_{h}'] = float(res.x[-1])
        W[head_rows(0, h)] += cfg['lam_q'] * torch.outer(phi, wn)
    # value at pos 3: H3 carries a big constant ("broadcast" vector).  Its direction nu (head space) is chosen so that
    # W_O nu points where the normalized MLP0 input under '+' has the least energy (generalized eigenproblem on
    # second moments of '+' activations -- a statistic, not a fit), giving a clean gate for MLP0 units.
    Wo = sd['blocks.0.proj.weight'].double()
    Woh = Wo[:, 3 * hd:4 * hd]
    M2 = cfg['M2plus']                     # 128x128 second moment of centered-normalized MLP0 input under '+'
    P1 = torch.eye(128, dtype=torch.float64) - 1.0 / 128   # centering
    A_ = Woh.T @ P1 @ Woh; B_ = Woh.T @ P1 @ M2 @ P1 @ Woh
    Lb = torch.linalg.cholesky(B_ + 1e-9 * torch.eye(hd, dtype=torch.float64))
    Li = torch.linalg.inv(Lb)
    ev_, evec_ = torch.linalg.eigh(Li @ A_ @ Li.T)
    nu = Li.T @ evec_[:, -1]; nu = nu / (P1 @ Woh @ nu).norm()
    W[head_rows(2, 3)] += cfg['lam_v'] * torch.outer(nu, wn)
    sd['blocks.0.qkv.weight'] = W.float()
    info['bcast_dir'] = (Wo[:, 3 * hd:4 * hd] @ nu).float()
    return sd, info

CFG = dict(seed=0, lam_tok=1000.0, lam_k=400.0, lam_q=400.0, lam_v=400.0, hubmap={0: 2, 1: 1, 2: 0, 3: 0})

if __name__ == '__main__':
    m = loadB()
    sd, info = build_stageA(m, CFG)
    print({k: v for k, v in info.items() if not torch.is_tensor(v)})
    mA = model.GPT(); mA.load_state_dict(sd); mA.eval()
    print('add acc', model.accuracy(mA, model.PLUS, n=5000))
    a, b, s = data(2000, op=model.MINUS)
    _, c = run(mA, s)
    att = c[1]['attn']
    print('L0 attention to pos3 at positions 4..10 (min over batch) per head:')
    print(att[:, :, 4:11, 3].amin(0))
    print('hub (pos3) attention, per head, mean over batch:')
    print(att[:, :, 3, :4].mean(0))
    print('hub min weight on target:', [float(att[:, h, 3, CFG['hubmap'][h]].min()) for h in range(4)])
    # exactness under '+'
    _, _, sp = data(3000, seed=5)
    print('max |logit diff| vs B under +:', float((mA(sp[:, :11]) - m(sp[:, :11])).abs().max()))
