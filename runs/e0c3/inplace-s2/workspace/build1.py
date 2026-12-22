"""Stage 1: layer-1 attention edits.
 (a) steer existing head HS (=L1H3) under '-' so that at answer position 7+i it reads b_i (b position 6-i), and copy the
     clean one-hot of b_i (written by stage 0) into its output;
 (b) repurpose the free head H1 (=L1H1) as a borrow comparator: at answer position 7+i it compares a_{i-1} vs b_{i-1}
     (tie broken by the previous output digit c_{i-1} == 9) and outputs 1 iff b wins (= borrow into digit i).
     Its original output is replaced by its mean; the new output is written only along a quiet direction omega."""
from common import *
import build0

HS = 3
TARGET_B = {7: 6, 8: 5, 9: 4, 10: 4}

class Designer:
    """Constrained minimum-within-class-variance linear functionals: w.mu_c + c0 = target_c for every class mean mu_c,
    minimizing w^T S_w w (S_w = pooled within-class covariance). Built only from activation statistics."""
    def __init__(self, X, masks, wts=None, affine=True):
        self.affine = affine
        self.mus = np.stack([X[mk].mean(0) for mk in masks])
        wts = wts or [1.0] * len(masks)
        R = np.concatenate([wt * (X[mk] - X[mk].mean(0))[:3000] for mk, wt in zip(masks, wts)])
        Sw = R.T @ R / len(R) + 1e-5 * np.eye(X.shape[1])
        D = X.shape[1]
        if affine:
            A = np.concatenate([self.mus, np.ones((len(masks), 1))], 1)
            S1 = np.zeros((D + 1, D + 1)); S1[:D, :D] = Sw; S1[D, D] = 1e-7
        else:
            A, S1 = self.mus, Sw
        self.Si = np.linalg.pinv(S1); self.A = A
        self.G = A @ self.Si @ A.T
    def __call__(self, targets):
        t = np.asarray(targets, float)
        w = self.Si @ self.A.T @ np.linalg.solve(self.G + 1e-9 * np.eye(len(t)), t)
        if not self.affine: return torch.tensor(w, dtype=torch.float32), 0.0
        return torch.tensor(w[:-1], dtype=torch.float32), float(w[-1])

def stage1(m, info, verbose=True):
    B0, B1 = m.blocks
    g1, b1 = B1.ln1.weight, B1.ln1.bias
    psi = info['psi']
    ss, _, _ = data(8000, 51, 11); sa, _, _ = data(8000, 52, 10)
    Rs, Ra = run(m, ss), run(m, sa)
    Ys, Ya = B1.ln1(Rs['x1']), B1.ln1(Ra['x1'])
    # original H1 mean output (for mean-ablation before repurposing H1)
    _, _, vv = B1.qkv(Ya).split(128, 2)
    vv = vv.view(len(Ya), 12, 4, 32).transpose(1, 2)
    yh1 = (Ra['att1'][:, 1] @ vv[:, 1])[:, 7:11].reshape(-1, 32).mean(0)
    # flat activation table (positions 0..10, sub and add)
    Yf = torch.cat([Ys[:, :11], Ya[:, :11]]).reshape(-1, 128).numpy()
    n = len(Ys)
    subf = np.repeat(np.concatenate([np.ones(n, bool), np.zeros(n, bool)]), 11)
    posf = np.tile(np.arange(11), 2 * n)
    tokf = torch.cat([ss[:, :11], sa[:, :11]]).reshape(-1).numpy()
    def rd(nm): return psi[nm] / g1          # functional on LN1 output giving psi . xhat (+ const)
    # ---- query-side designer: classes (answer position p, own token t), add+sub pooled
    qcls, qlab = [], []
    for p in range(7, 11):
        for t in ([12] if p == 7 else range(10)):
            mk = (posf == p) & (tokf == t)
            if mk.sum() > 20: qcls.append(mk); qlab.append((p, t))
    QD = Designer(Yf, qcls)
    pq = {p: QD([1.0 if lab[0] == p else 0.0 for lab in qlab]) for p in range(7, 11)}
    t9 = QD([1.0 if lab[1] == 9 else 0.0 for lab in qlab])
    # ---------------- (a) steered head HS ----------------
    sl = slice(HS * 32, (HS + 1) * 32)
    Wq, Wk, Wv = B1.qkv.weight[0:128][sl], B1.qkv.weight[128:256][sl], B1.qkv.weight[256:384][sl]
    bk = B1.qkv.bias[128:256][sl]
    Ka = (Ya[:, :11] @ Wk.T + bk).reshape(-1, 32)
    ev, U = torch.linalg.eigh(torch.cov(Ka.T))
    e = {4: U[:, 0], 5: U[:, 1], 6: U[:, 2]}          # key directions with least variance under '+'
    # steering strength Mq*kappa/sqrt(32) = 16 nats = worst original competitor gap (4.46) + ln(11) + ln(1e4)
    kappa, Mq = 9.5, 9.5
    # remove the original key components along e_4..e_6 (low variance under '+'; their per-position mean is replaced
    # by the overall mean so the steering query term meets a constant, softmax-invariant key component under '+')
    Eb = torch.stack([e[4], e[5], e[6]], 1)                      # (32,3)
    kmean = Ka.mean(0)
    Wk -= Eb @ (Eb.T @ Wk)
    bk -= Eb @ (Eb.T @ bk) - Eb @ (Eb.T @ kmean)
    # key functionals: 1 on ('-', position j), 0 on every other (op, position) class, least within-class variance
    pcls = [(subf == s_) & (posf == p) for s_ in (True, False) for p in range(11)]
    plab = [(s_, p) for s_ in (True, False) for p in range(11)]
    PD = Designer(Yf, pcls)
    for j in [4, 5, 6]:
        w, c = PD([1.0 if l == (True, j) else 0.0 for l in plab])
        Wk += kappa * torch.outer(e[j], w)
        bk += kappa * e[j] * c
    for p in range(7, 11):
        w, c = pq[p]
        Wq += Mq * torch.outer(e[TARGET_B[p]], w)
        B1.qkv.bias[0:128][sl] += Mq * e[TARGET_B[p]] * c
    Va = (Ya[:, :11] @ Wv.T).reshape(-1, 32)
    evv, Uv = torch.linalg.eigh(torch.cov(Va.T))
    nu = {f'D{d}': Uv[:, d] for d in range(10)}; nu['F'] = Uv[:, 10]
    for nm, vec in nu.items():
        r = rd(nm); Wv += 3.0 * torch.outer(vec, r); B1.qkv.bias[256:384][sl] += -3.0 * vec * float(b1 @ r)
    # op coordinate G = sG * (1 - flag readout of the attended b position), then compensated by proj.bias:
    # ~0 under '+', a constant -2*gdir under '-' (attention on the b position is ~1 there)
    cG = Uv[:, 11]
    WoHS = B1.proj.weight[:, sl]
    sG = 2.0 / float((WoHS @ cG).norm())     # residual magnitude 2
    rF = rd('F'); valF = float((Ys[:, 4:7].reshape(-1, 128) @ rF - b1 @ rF).mean())
    Wv += -sG * torch.outer(cG, rF / valF)
    B1.qkv.bias[256:384][sl] += sG * cG * (1.0 + float(b1 @ rF) / valF)
    gdir = WoHS @ cG; gdir = gdir / gdir.norm()
    B1.proj.bias -= sG * (WoHS @ cG)              # compensated: ~0 under '+', -2*gdir under '-'
    nu['G'] = cG
    # ---------------- (b) free head H1 -> borrow comparator ----------------
    h1 = slice(32, 64)
    kcls, klab = [], []
    for j in [0, 1, 2]:
        for d in range(10): kcls.append((posf == j) & (tokf == d)); klab.append(('a', j, d))
    for j in [4, 5, 6]:
        for d in range(10): kcls.append(subf & (posf == j) & (tokf == d)); klab.append(('b', j, d))
    zc = [(subf & (posf == 3)), (~subf & (posf == 3))] + [(posf == j) for j in range(7, 11)]
    zl = [('s3', 3, None), ('p3', 3, None)] + [('z', j, None) for j in range(7, 11)]
    KD = Designer(Yf, kcls + zc, [1.0] * len(kcls) + [0.3] * len(zc))
    labs = klab + zl
    plus3 = KD([1.0 if l[0] == 'p3' else 0.0 for l in labs])
    code = {r: KD([1.0 if (l[0] == 'a' and l[1] == 2 - r) or (l[0] == 'b' and l[1] == 6 - r) else 0.0 for l in labs]) for r in range(3)}
    # digit value: separate key coordinates for the a digit at position 2-r and for the b digit at position 6-r.
    # a side: functional exact on position j=2-r (classes by digit), ~0 in mean on every other position class.
    def psi_unit(nm, tgt):
        r_ = rd(nm); val = float((torch.tensor(Yf[subf & tgt]) @ r_ - b1 @ r_).mean())
        return r_ / val, float(-(b1 @ r_) / val)
    Aval, Bval, Ca, Cb = {}, {}, {}, {}
    others = lambda keep: [((posf == jj) & (subf | (jj < 3)), jj) for jj in range(11) if jj not in keep]
    for r in range(3):
        j, bp = 2 - r, 6 - r
        tgt_a = [(posf == j) & (tokf == d) for d in range(10)]
        tgt_b = [subf & (posf == bp) & (tokf == d) for d in range(10)]
        oth = [mk for mk, _ in others((j, bp))]
        othv = [(-2.0 if jj == 3 else 0.0) for _, jj in others((j, bp))]   # push the '-' position well below
        # a-digit value: = d at a position j, exactly 0 at paired b position
        Aval[r] = Designer(Yf, tgt_a + tgt_b)([float(d) for d in range(10)] + [0.0] * 10)
        # b-digit value: = d at paired b position, exactly 0 at a position j
        Bval[r] = Designer(Yf, tgt_b + tgt_a)([float(d) for d in range(10)] + [0.0] * 10)
        # position codes (a side / b side): 1 on own position, exactly 0 on the paired one, ~0 in mean elsewhere
        Dc = Designer(Yf, tgt_a + tgt_b + oth, [1.0] * 20 + [0.2] * len(oth))
        Ca[r] = Dc([1.0] * 10 + [0.0] * 10 + othv)
        Cb[r] = Dc([0.0] * 10 + [1.0] * 10 + othv)
    bmark = KD([1.0 if l[0] == 'b' else 0.0 for l in labs])
    if verbose:
        for nm, f, tf in [('plus3', plus3, lambda j, d, s: float(j == 3 and not s)),
                          ('code0', code[0], lambda j, d, s: float(j in (2, 6))), ('code1', code[1], lambda j, d, s: float(j in (1, 5))),
                          ('A0', Aval[0], lambda j, d, s: float(d) if j == 2 else 0.0),
                          ('A1', Aval[1], lambda j, d, s: float(d) if j == 1 else 0.0),
                          ('B0', Bval[0], lambda j, d, s: float(d) if j == 6 else 0.0),
                          ('Ca0', Ca[0], lambda j, d, s: float(j == 2)), ('Cb0', Cb[0], lambda j, d, s: float(j == 6)),
                          ('Ca1', Ca[1], lambda j, d, s: float(j == 1)), ('Cb1', Cb[1], lambda j, d, s: float(j == 5)),
                          ('bmark', bmark, lambda j, d, s: float(j in (4, 5, 6)))]:
            v = Yf @ f[0].numpy() + f[1]
            errs = []
            for j in range(11):
                mk = (posf == j) & (subf | (j < 3) | (j == 3))
                errs.append(float(np.abs(v[mk] - np.array([tf(j, d, s) for d, s in zip(tokf[mk], subf[mk])])).max().round(3)))
            print('  ', nm, 'max|err| by pos', errs)
        for nm, f, tf in [('pq8', pq[8], lambda p, t: float(p == 8)), ('t9', t9, lambda p, t: float(t == 9))]:
            v = Yf @ f[0].numpy() + f[1]; mk = posf >= 7
            print('  ', nm, 'max|err| on answer positions', np.abs(v[mk] - np.array([tf(p, t) for p, t in zip(posf[mk], tokf[mk])])).max().round(3))
    Wk1 = torch.zeros(32, 128); bk1 = torch.zeros(32)
    # key coords: 0 '+'@pos3, 1..3 position code of digit index 0..2, 4..6 digit value for digit index 0..2, 7 b-marker
    kc = {0: plus3, 13: bmark}
    for r in range(3): kc[1 + r] = Ca[r]; kc[4 + r] = Cb[r]; kc[7 + r] = Aval[r]; kc[10 + r] = Bval[r]
    # key 14: "is position 7", exactly 0 on all operand-position classes
    opcls = [(posf == j) & (tokf == d) & (subf | (j < 3)) for j in [0, 1, 2, 4, 5, 6] for d in range(10)]
    kc[14] = Designer(Yf, opcls + [posf == 7])([0.0] * len(opcls) + [1.0])
    for r, (w, c) in kc.items(): Wk1[r] = w; bk1[r] = c
    beta, tau, M1, M0 = 40.0, 20.0, 650.0, 0.0
    Wq1 = torch.zeros(32, 128); bq1 = torch.zeros(32)
    bq1[0] = M0
    # query position p compares digit index r(p) = p-8 (pos 7 selects digit 0 but forbids b => no borrow)
    for p, r in [(8, 0), (9, 1), (10, 2)]:
        for cc, sc in ((1 + r, M1), (4 + r, M1), (7 + r, beta), (10 + r, beta)):
            Wq1[cc] += sc * pq[p][0]; bq1[cc] += sc * pq[p][1]
    bq1[14] = 300.0     # constant pull toward position 7 itself: wins at query 7 (no borrow), loses to targets at 8..10
    Wq1[13] += 2 * tau * t9[0]; bq1[13] += -tau + 2 * tau * t9[1]
    Wv1 = torch.zeros(32, 128); bv1 = torch.zeros(32)
    Wv1[0] = bmark[0]; bv1[0] = bmark[1]
    s32 = 32 ** 0.5
    B1.qkv.weight[0:128][h1] = Wq1 * s32; B1.qkv.bias[0:128][h1] = bq1 * s32
    B1.qkv.weight[128:256][h1] = Wk1; B1.qkv.bias[128:256][h1] = bk1
    B1.qkv.weight[256:384][h1] = Wv1; B1.qkv.bias[256:384][h1] = bv1
    # output: mean-ablate the old H1 output, then write borrow along a quiet residual direction omega
    B1.proj.bias += B1.proj.weight[:, h1] @ yh1
    xb = Ra['xb'][:, 7:11].reshape(-1, 128)
    xh = (xb - xb.mean(-1, keepdim=True)) / xb.std(-1, unbiased=False, keepdim=True)
    Cc = torch.eye(128) - 1.0 / 128
    M2 = Cc @ (xh.T @ xh / len(xh)) @ Cc + 1e3 * torch.ones(128, 128) / 128
    for v_ in psi.values(): M2 += 1e3 * torch.outer(v_, v_)
    evo, Uo = torch.linalg.eigh(M2)
    omega = Uo[:, 0]
    B1.proj.weight[:, h1] = 0
    B1.proj.weight[:, 32] = 10.0 * omega
    return dict(e=e, nu=nu, omega=omega, gdir=gdir, yh1=yh1, orig_h1_att=Ra['att1'][:, 1], vv=vv[:, 1])

def borrow_check(m, n=4000, seed=61):
    ss, a, b = data(n, seed, 11)
    R = run(m, ss)
    att1 = R['att1'][:, 1]
    out = []
    for i, p in enumerate(range(7, 11)):
        br = ((a % 10 ** i) < (b % 10 ** i)).astype(float) if i > 0 else np.zeros(len(a))
        wb = att1[:, p, 4:7].sum(-1).numpy()
        out.append((p, np.abs(wb - br).max().round(4), int((np.abs(wb - br) > 0.3).sum())))
    return out, R

if __name__ == '__main__':
    m = model.load('B.pt')
    info = build0.stage0(m, verbose=False)
    info1 = stage1(m, info)
    print('add acc', model.accuracy(m, 10, n=4000))
    out, R = borrow_check(m)
    print('borrow (pos, max err, n bad):', out)
    att = R['att1'][:, HS]
    print('HS min attention on target b:', [round(att[:, p, TARGET_B[p]].min().item(), 4) for p in range(7, 11)])
