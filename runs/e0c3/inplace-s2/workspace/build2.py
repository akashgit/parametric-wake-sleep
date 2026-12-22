"""Stage 2: layer-1 MLP.  Free 210 low-importance units (mean-ablated), then repurpose 209 of them:
  - 8 units (4 saturating pairs): per-position remainder of the freed units' mean (keeps '+' exact);
  - 200 lookup units (alpha = a_i, beta = b_i, r = borrow): active only under '-' at positions 7..9, each writes the
    logit of digit (alpha - beta - r) mod 10.  beta comes from HS (clean one-hot), r from H1 (borrow comparator),
    alpha from B's own layer-0 digit representation, read within the b_i = beta slice;
  - 1 unit: under '-' at position 10 write digit 0 (c3 = 0 because a >= b)."""
from common import *
import build0, build1
from build1 import Designer

def _ab(s):
    d = s[:, :7].numpy()
    return d[:, 0] * 100 + d[:, 1] * 10 + d[:, 2], d[:, 4] * 100 + d[:, 5] * 10 + d[:, 6]

def h1_position_means():
    o = model.load('B.pt'); B1 = o.blocks[1]
    sa, _, _ = data(8000, 52, 10)
    R = run(o, sa)
    y = B1.ln1(R['x1'])
    _, _, v = B1.qkv(y).split(128, 2)
    v = v.view(len(y), 12, 4, 32).transpose(1, 2)[:, 1]
    yh = R['att1'][:, 1] @ v                       # (N,12,32)
    Wo = B1.proj.weight[:, 32:64]
    per = {p: Wo @ yh[:, p].mean(0) for p in range(7, 11)}
    pooled = Wo @ yh[:, 7:11].reshape(-1, 32).mean(0)
    return {p: per[p] - pooled for p in range(7, 11)}

def logit_dirs(m):
    """Residual directions u_t raising logit t (after final LN) relative to the other digits."""
    G = m.head.weight[:10] * m.lnf.weight[None]     # (10,128)
    C = torch.eye(128) - 1.0 / 128
    U = {}
    for t in range(10):
        u = C @ (G[t] - G.mean(0)); U[t] = u / u.norm()
    return U

def stage2(m, info, info1, verbose=True, nfree=210, A=150.0):
    B1 = m.blocks[1]
    # importance of each layer-1 unit, measured by its direct effect on the centred digit logits (layer 1 is the last
    # layer, so this is the only way a unit acts on the output)
    sa0, _, _ = data(20000, 81, 10)
    R = run(m, sa0)
    h_ = R['h1'][:, 7:11]
    Gh = m.head.weight[:10] * m.lnf.weight[None]; Gh = Gh - Gh.mean(0, keepdim=True)
    Lw = Gh @ B1.out.weight
    # worst case over input classes (position, a_i, b_i, carry-in): a unit that matters only for a rare digit pattern
    # is not averaged away.  importance = max_class |class-mean deviation| + within-class rms, times logit norm.
    aa0, bb0 = _ab(sa0)
    gm = h_.mean(0)                                                    # (4,512) per-position mean
    worst = torch.zeros(h_.shape[-1]); wrms = torch.zeros(h_.shape[-1])
    for i in range(4):
        ai, bi = (aa0 // 10 ** i) % 10, (bb0 // 10 ** i) % 10
        ci = ((aa0 % 10 ** i) + (bb0 % 10 ** i)) >= 10 ** i if i > 0 else np.zeros_like(aa0, bool)
        key = ai * 20 + bi * 2 + ci
        for kv in np.unique(key):
            sel = torch.from_numpy(key == kv)
            if sel.sum() < 5: continue
            hc = h_[sel, i]
            worst = torch.maximum(worst, (hc.mean(0) - gm[i]).abs())
            wrms = torch.maximum(wrms, hc.std(0, unbiased=False))
    imp = (worst + wrms) * Lw.norm(dim=0)
    free = torch.argsort(imp)[:nfree]
    mean = R['h1'][:, 7:11].mean((0, 1))
    ppos = {p: B1.out.weight[:, free] @ (R['h1'][:, p, free].mean(0) - mean[free]) for p in range(7, 11)}  # per-position remainder
    B1.out.bias += (B1.out.weight[:, free] * mean[free]).sum(1)
    B1.out.weight[:, free] = 0; B1.fc.weight[free] = 0; B1.fc.bias[free] = -1.0
    fi = iter(free.tolist())
    # activations: raw centered residual at MLP1 input, answer positions. Units are made homogeneous in this
    # vector (no free bias), so LayerNorm's 1/sigma scaling cannot move any decision threshold.
    g2, be2 = B1.ln2.weight, B1.ln2.bias
    # exact reference "one": constant c*u added to layer-1 attention output along the quietest residual direction u;
    # old MLP1 units and the unembedding are made blind to u (it carries ~no information under '+').
    ss0, _, _ = data(6000, 91, 11); sa1, _, _ = data(6000, 92, 10)
    X = torch.cat([run(m, ss0)['xb'][:, 7:11], run(m, sa1)['xb'][:, 7:11]]).reshape(-1, 128)
    Xc = X - X.mean(-1, keepdim=True)
    Cc = torch.eye(128) - 1.0 / 128
    M2 = Cc @ (Xc.T @ Xc / len(Xc)) @ Cc + 1e3 * torch.ones(128, 128) / 128
    for v_ in list(info['psi'].values()) + [info1['omega']]: M2 += 1e3 * torch.outer(v_, v_)
    u_one = torch.linalg.eigh(M2)[1][:, 0]
    c_one = 2.0
    B1.proj.bias += c_one * u_one
    gu = g2 * u_one; gu = gu / gu.norm()
    B1.fc.weight -= torch.outer(B1.fc.weight @ gu, gu)
    gf = m.lnf.weight * u_one; gf = gf / gf.norm()
    m.head.weight -= torch.outer(m.head.weight @ gf, gf)
    ss, a, b = data(12000, 82, 11); sa, a2, b2 = data(12000, 83, 10)
    Rs, Ra = run(m, ss), run(m, sa)
    def cen(x): return (x - x.mean(-1, keepdim=True))
    Zs, Za = cen(Rs['xb'])[:, 7:11].numpy(), cen(Ra['xb'])[:, 7:11].numpy()
    n = len(Zs)
    Zf = np.concatenate([Zs.reshape(-1, 128), Za.reshape(-1, 128)])
    sub = np.repeat(np.concatenate([np.ones(n, bool), np.zeros(n, bool)]), 4)
    pos = np.tile(np.arange(7, 11), 2 * n)
    aa, bb = np.concatenate([a, a2]), np.concatenate([b, b2])
    idx = np.repeat(np.arange(2 * n), 4); pi = pos - 7
    A_ = (aa[idx] // 10 ** pi) % 10; B_ = (bb[idx] // 10 ** pi) % 10
    BR = np.where(pi > 0, (aa[idx] % 10 ** pi) < (bb[idx] % 10 ** pi), False)
    def fc_set(u, w):  # unit pre-activation = w . xcentered / sigma
        B1.fc.weight[u] = w / g2; B1.fc.bias[u] = -float((w / g2) @ be2)
    # generic classes (op, pos)
    base = [(sub == s_) & (pos == p) for s_ in (True, False) for p in range(7, 11)]
    blab = [(s_, p) for s_ in (True, False) for p in range(7, 11)]
    D0 = Designer(Zf, base, affine=False)
    one = D0([1.0] * 8)[0]
    Fd = D0([1.0 if l[0] else 0.0 for l in blab])[0]
    P10 = D0([1.0 if l[1] == 10 else 0.0 for l in blab])[0]
    pdet = {p: D0([1.0 if l[1] == p else 0.0 for l in blab])[0] for p in range(7, 11)}
    # per-position remainder of the freed units' mean: saturating clipped pairs, exactly 1 at position p, 0 elsewhere,
    # independent of the LayerNorm scale (k from the largest sigma seen at answer positions)
    sig = np.sqrt((Zf ** 2).mean(1)); kc = 2.5 * float(sig.max()); one_c = u_one / c_one
    for p in range(7, 11):
        u1, u2 = next(fi), next(fi)
        fc_set(u1, kc * (pdet[p] - 0.5 * one_c)); B1.out.weight[:, u1] = ppos[p]
        fc_set(u2, kc * (pdet[p] - 0.5 * one_c)); B1.fc.bias[u2] -= 1.0; B1.out.weight[:, u2] = -ppos[p]
    if verbose:
        for p in range(7, 11):
            v = Zf @ pdet[p].numpy(); print('pdet', p, 'on', v[pos == p].min().round(3), v[pos == p].max().round(3), 'off max|.|', np.abs(v[pos != p]).max().round(3), ' sigma max', sig.max().round(3))
    m79 = sub & (pos <= 9)
    # b_i detector and borrow detector ('-', positions 7..9), classes (pos, value)
    def des(labels, vals):
        cls = [m79 & (labels == v_) & (pos == p) for p in range(7, 10) for v_ in vals]
        keep = [c.sum() > 10 for c in cls]
        cls = [c for c, k_ in zip(cls, keep) if k_]
        labs = [v_ for p in range(7, 10) for v_, k_ in zip(vals, keep[(p - 7) * len(vals):(p - 6) * len(vals)]) if k_]
        wts = [1.0] * len(cls)
        D = Designer(Zf, cls, wts, affine=False)
        return {v_: D([1.0 if l == v_ else 0.0 for l in labs])[0] for v_ in vals}, D, labs
    Bdet, _, _ = des(B_, list(range(10)))
    Rd, RD, rl = des(BR.astype(int), [0, 1])
    Rdet = Rd[1]
    # precise "one" on the '-' answer-position classes
    cls1 = [m79 & (pos == p) & (B_ == v_) for p in range(7, 10) for v_ in range(10)]
    clsA = [~sub & (pos == p) for p in range(7, 11)]
    # '+' indicator: exactly 0 on the '-' classes (pos 7..9, by b digit), ~1 on '+' (uses HS's G coordinate + u_one)
    Gadd = Designer(Zf, cls1 + clsA, [1.0] * len(cls1) + [0.2] * len(clsA), affine=False)([0.0] * len(cls1) + [1.0] * len(clsA))[0]
    # a_i detector within each b_i slice: classes (pos, a) with b_i = beta -> 1/0; other slices (pos, b) -> 0
    Qdet = {}
    for beta in range(10):
        cls, labs, wts = [], [], []
        for p in range(7, 10):
            for al in range(10):
                c = m79 & (B_ == beta) & (A_ == al) & (pos == p)
                if c.sum() > 5: cls.append(c); labs.append(al); wts.append(1.0)
            for b2_ in range(10):
                if b2_ == beta: continue
                c = m79 & (B_ == b2_) & (pos == p)
                if c.sum() > 5: cls.append(c); labs.append(None); wts.append(0.3)
            cls.append(~sub & (pos == p)); labs.append(None); wts.append(0.05)     # keep Q ~0 under '+'
        cls += [~sub & (pos == 10), sub & (pos == 10)]; labs += [None, None]; wts += [0.05, 0.05]

        D = Designer(Zf, cls, wts, affine=False)
        for al in range(10): Qdet[(al, beta)] = D([1.0 if l == al else 0.0 for l in labs])[0]
    ev = lambda w, X: X @ w.numpy()
    if verbose:
        def rng(w, pm, nm):
            v = ev(w, Zf); return (v[pm].min().round(2), v[pm].max().round(2), v[nm].max().round(2), v[nm].min().round(2))
        print('one  all [min,max]', ev(one, Zf).min().round(3), ev(one, Zf).max().round(3))
        print('F  pos[min,max] neg[max,min]', rng(Fd, sub, ~sub))
        print('R ', rng(Rdet, m79 & BR, m79 & ~BR))
        print('P10', rng(P10, pos == 10, pos != 10))
        for k in range(10): print('B', k, rng(Bdet[k], m79 & (B_ == k), m79 & (B_ != k)))
        worst = 0
        for (al, beta), w in Qdet.items():
            v = ev(w, Zf); sl_ = m79 & (B_ == beta)
            tr, fa = v[sl_ & (A_ == al)], v[sl_ & (A_ != al)]
            if len(tr): worst = max(worst, fa.max() - tr.min() + 1)
        print('Q worst (false max - true min + 1)', round(float(worst), 3))
    # lookup units
    U = logit_dirs(m)
    # gate strengths from activation statistics (printed in verbose mode):
    #   Lg*min(Gadd on '+') > max non-gating part on '+' (3.9);  Lp*min(P10) > max non-gating part at '-' pos 10 (2.8)
    # TH = 0: every target unit fires (min non-gating part on targets 0.53 > gate errors 0.27); same-slice wrong-a units
    # may fire too but always weaker (within-slice gap >= 0.18), and the final argmax picks the largest.
    lamB, lamR, Lp, Lg, TH = 8.0, 6.0, 4.0, 6.0, 0.0
    for al in range(10):
        for beta in range(10):
            for r in range(2):
                u = next(fi)
                Rr = Rdet if r == 1 else (Fd - Rdet)
                w = Qdet[(al, beta)] + lamB * (Bdet[beta] - Fd) + lamR * (Rr - Fd) - Lg * Gadd - Lp * P10 + TH * Fd
                fc_set(u, w)
                t = (al - beta - r) % 10
                B1.out.weight[:, u] = A * U[t]
    if verbose:
        BRi = BR.astype(int)
        worst_t, worst_f = 9e9, -9e9
        for al in range(10):
            for beta in range(10):
                for r in range(2):
                    Rr = Rdet if r == 1 else (Fd - Rdet)
                    w = Qdet[(al, beta)] + lamB * (Bdet[beta] - Fd) + lamR * (Rr - Fd) - Lg * Gadd - Lp * P10 + TH * Fd
                    v = ev(w, Zf)
                    tgt = m79 & (A_ == al) & (B_ == beta) & (BRi == r)
                    if tgt.any(): worst_t = min(worst_t, v[tgt].min())
                    worst_f = max(worst_f, v[~tgt].max())
        print('lookup units: min pre on targets %.3f, max pre on non-targets %.3f (raw units)' % (worst_t, worst_f))
        qa = max(np.abs(ev(w, Zf[~sub])).max() for w in Qdet.values()); qs = max(np.abs(ev(w, Zf[sub & (pos == 10)])).max() for w in Qdet.values())
        print('  max |Q| on add', qa.round(2), ' on sub pos10', qs.round(2))
        # per-term diagnostics on targets (sub, pos 7..9): each term's worst deviation from its ideal value
        Fv, Gv, Pv, Rv = ev(Fd, Zf), ev(Gadd, Zf), ev(P10, Zf), ev(Rdet, Zf)
        Bv = np.stack([ev(Bdet[k], Zf) for k in range(10)], 1)
        tB = Bv[np.arange(len(Zf)), np.clip(B_, 0, 9)]
        mk = m79
        print('  target term ranges: F', Fv[mk].min().round(3), Fv[mk].max().round(3), '| Gadd', Gv[mk].min().round(3), Gv[mk].max().round(3),
              '| P10', Pv[mk].min().round(3), Pv[mk].max().round(3), '| B_true-F', (tB - Fv)[mk].min().round(3), (tB - Fv)[mk].max().round(3),
              '| R-F*br', (Rv - Fv * BR)[mk].min().round(3), (Rv - Fv * BR)[mk].max().round(3))
        for nm, mm in [('add', ~sub), ('sub pos10', sub & (pos == 10))]:
            print('  ', nm, 'Gadd range', Gv[mm].min().round(3), Gv[mm].max().round(3), 'P10', Pv[mm].min().round(3), Pv[mm].max().round(3))
        # worst-case of the non-gating part of every lookup unit, on '+' and on '-' position 10
        mx_add, mx_p10, mn_t = -9e9, -9e9, 9e9
        for al in range(10):
            for beta in range(10):
                for r in range(2):
                    Rr = Rdet if r == 1 else (Fd - Rdet)
                    w0 = Qdet[(al, beta)] + lamB * (Bdet[beta] - Fd) + lamR * (Rr - Fd)
                    v = ev(w0, Zf)
                    mx_add = max(mx_add, v[~sub].max()); mx_p10 = max(mx_p10, v[sub & (pos == 10)].max())
                    tgt = m79 & (A_ == al) & (B_ == beta) & (BR.astype(int) == r)
                    if tgt.any(): mn_t = min(mn_t, v[tgt].min())
        print('  non-gating part: max on add %.2f, max on sub pos10 %.2f, min on targets %.3f' % (mx_add, mx_p10, mn_t))
        print('Gadd on add range', ev(Gadd, Zf[~sub]).min().round(3), ev(Gadd, Zf[~sub]).max().round(3), ' on sub[7..9] max|.|', np.abs(ev(Gadd, Zf[m79])).max().round(3))
    u = next(fi)
    fc_set(u, P10 - 0.5 * Fd - Lg * Gadd)
    B1.out.weight[:, u] = 2 * A * U[0]
    return dict(free=free, det=dict(G=Gadd, F=Fd, P10=P10, R=Rdet, B=Bdet, Q=Qdet))

def build():
    m = model.load('B.pt')
    info = build0.stage0(m, verbose=False)
    info1 = build1.stage1(m, info, verbose=False)
    info2 = stage2(m, info, info1, verbose=True)
    return m

if __name__ == '__main__':
    m = build()
    print('add acc', model.accuracy(m, 10, n=4000), 'sub acc', model.accuracy(m, 11, n=4000))
    torch.save(m.state_dict(), 'edited.pt')
