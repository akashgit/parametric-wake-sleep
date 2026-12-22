"""Stage D: MLP1 read-out of the subtraction digit.

At answer position P = 7+i (i = 0,1,2) the MLP1 input carries, along two U-directions that are exactly zero under '+':
   s_D = S_D (2 w - 1),  w = attention of the diff head on the hub ~ sigmoid(kappa e_i),  e_i = a_i - b_i
   s_B = S_B beta_i      (borrow into digit i, from the borrow head)
We read the single scalar  xi = s_D + Lam * s_B / S_B  (Lam > range of s_D, so the beta=0 and beta=1 classes sit on
disjoint segments of one line) and implement a piecewise-linear function of xi that passes through the target vector
T_{(e-beta) mod 10} at the (measured) mean xi of every class (e, beta): one constant unit plus one ReLU knot per class mean.
All units are gated on the answer-position features (pos7+pos8+pos9) so they are off at every other position and under
'+'.  One more unit, gated on pos10, writes T_0 (the 4th digit of a-b is always 0 for a >= b).
T_d are huge (M_T >> residual) vectors whose LayerNorm image makes digit d the arg-max of the unembedding."""
from common import *
from stageC import build_stageC, CFGC
from stageB import CFGB

CFGD = dict(Lam=1600.0, G_r=700.0, O=700.0, M_T=1.0e9, s=1e-2, H10=1e3)

def target_dirs(sd):
    """t_d: zero-mean unit-RMS vectors (final-LN output space) whose unembedding favours digit d against all 12 others."""
    Wh = sd['head.weight'].double(); gf = sd['lnf.weight'].double(); bf = sd['lnf.bias'].double()
    T = []
    for d in range(10):
        others = [j for j in range(13) if j != d]
        v = gf * (Wh[d] - Wh[others].mean(0))
        v = v - v.mean(); v = v / v.norm() * 128 ** 0.5
        T.append(v)
    T = torch.stack(T)
    logits = (T * gf) @ Wh.T + bf @ Wh.T
    marg = torch.stack([logits[d, d] - torch.cat([logits[d, :d], logits[d, d + 1:]]).max() for d in range(10)])
    return T, marg

def build_stageD(cfgD=CFGD):
    sd, iA, iB, iC = build_stageC()
    mC = model.GPT(); mC.load_state_dict(sd); mC.eval()
    names, ix = iC['names'], iC['ix']
    fd = iB['feat_dir']
    zD, zB = iC['sig_dir']['D'], iC['sig_dir']['Bh']
    Lam, S_B = cfgD['Lam'], CFGC['S_B']
    rxi = zD + (Lam / S_B) * zB                      # xi = x . rxi  (raw)
    # ---- measured class means of xi (statistics of activations under '-')
    a, b, sm = data(20000, seed=61, op=model.MINUS)
    x2 = pre_mlp1(mC, sm[:, :11]).double()
    sig2 = float(x2[:, 7:10].std(-1, unbiased=False).mean())
    A, Bt, Ct = digits(a), digits(b), sm[:, 8:11].numpy()
    pts = {}
    for P in (7, 8, 9):
        i = P - 7
        e = A[:, i] - Bt[:, i]
        beta = (Ct[:, i - 1] + Bt[:, i - 1] > A[:, i - 1]).astype(int) if i > 0 else np.zeros(len(a), int)
        xi = (x2[:, P] @ rxi).numpy()
        for k in range(-9, 10):
            for bb_ in (0, 1):
                msk = (e == k) & (beta == bb_)
                if msk.any(): pts.setdefault((k, bb_), []).append(xi[msk])
    cls = sorted(pts, key=lambda kb: np.concatenate(pts[kb]).mean())
    mu = np.array([np.concatenate(pts[kb]).mean() for kb in cls])
    half = np.array([np.abs(np.concatenate(pts[kb]) - m).max() for kb, m in zip(cls, mu)])
    digit = [(k - bb_) % 10 for k, bb_ in cls]
    info = dict(sig2=sig2, classes=cls, mu=mu, half=half, digit=digit)
    # ---- target vectors
    tdir, marg = target_dirs(sd)
    info['target_margins'] = marg
    Tv = cfgD['M_T'] * tdir / 128 ** 0.5             # raw vectors; norm M_T
    # ---- piecewise-linear interpolant through (mu_k, T_digit_k)
    n = len(mu)
    slopes = [(Tv[digit[k + 1]] - Tv[digit[k]]) / (mu[k + 1] - mu[k]) for k in range(n - 1)]
    units = [('const', None, Tv[digit[0]])]
    for k in range(n - 1):
        a_k = slopes[k] - (slopes[k - 1] if k > 0 else 0)
        units.append(('knot', mu[k], a_k))
    units.append(('p10', None, Tv[0]))
    free1 = iB['free1'].tolist()
    assert len(units) <= len(free1), (len(units), len(free1))
    g2, b2 = sd['blocks.1.ln2.weight'].double(), sd['blocks.1.ln2.bias'].double()
    fcW = sd['blocks.1.fc.weight'].double(); fcb = sd['blocks.1.fc.bias'].double(); outW = sd['blocks.1.out.weight'].double()
    # position features as seen by MLP1 (LN2-normalized), measured per answer position
    n2 = normed(x2)
    m2 = {P: float((n2[:, P] @ fd[f'pos{P}']).mean()) for P in (7, 8, 9, 10)}
    info['m2'] = m2
    m_pos = 1.0
    f789 = fd['pos7'] / m2[7] + fd['pos8'] / m2[8] + fd['pos9'] / m2[9]
    s, G = cfgD['s'], cfgD['G_r']
    used = []
    for (kind, th, vec), ui in zip(units, free1):
        # desired pre-activation as a function of the normalized LN2 input n:  w_n . n + c
        if kind == 'knot':      # s * (xi + O g - (th + O)),  g = sum phi_789/m ~ 1 at answer positions, 0 elsewhere
            O = cfgD['O']
            w_n = s * (sig2 * rxi + O * f789); c = -s * (th + O); out = vec / s
        elif kind == 'const':   # s * G * (sum phi_789 / m - 1/2)
            w_n = s * (G / m_pos) * f789; c = -s * G / 2; out = vec / (s * G / 2)
        else:                   # pos10 gate
            w_n = s * (cfgD['H10'] / m2[10]) * fd['pos10']; c = -s * cfgD['H10'] / 2; out = vec / (s * cfgD['H10'] / 2)
        w = w_n / g2
        fcW[ui] = w; fcb[ui] = c - w @ b2; outW[:, ui] = out
        used.append(ui)
    sd['blocks.1.fc.weight'] = fcW.float(); sd['blocks.1.fc.bias'] = fcb.float(); sd['blocks.1.out.weight'] = outW.float()
    info['units1'] = used
    return sd, (iA, iB, iC, info)

if __name__ == '__main__':
    sd, (iA, iB, iC, iD) = build_stageD()
    print('m2', iD['m2'])
    print('sig2', iD['sig2'], ' target margins', iD['target_margins'].numpy().round(2))
    gaps = np.diff(iD['mu']); h = iD['half']
    print('n classes', len(iD['mu']), ' worst interpolation fraction nu = half-spread / gap:',
          float(max((h[:-1] / gaps).max(), (h[1:] / gaps).max())))
    m = model.GPT(); m.load_state_dict(sd); m.eval()
    print('add acc', model.accuracy(m, model.PLUS, n=10000, seed=1), ' sub acc', model.accuracy(m, model.MINUS, n=10000, seed=2))
