"""Construct edited.pt from B.pt by reasoning + linear algebra on B's weights.
No gradient descent, no fitting to input->output examples.  See report.md.
Run: python3 build.py"""
import itertools, sys
import torch, numpy as np, model as M
torch.set_grad_enabled(False)
np.set_printoptions(precision=4, suppress=True, linewidth=180)

sd0 = torch.load('B.pt', map_location='cpu')
W = {k: v.double().numpy().copy() for k, v in sd0.items()}
d, NH, HD, EPS = 128, 4, 32, 1e-5
one = np.ones(d) / np.sqrt(d)

def ln(x, g, b):
    mu = x.mean(-1, keepdims=True); var = ((x - mu) ** 2).mean(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + EPS) * g + b

def to_model(Wd):
    sd = {k: torch.tensor(v, dtype=torch.float32) for k, v in Wd.items()}
    mdl = M.GPT(m=[sd[f"blocks.{i}.fc.weight"].shape[0] for i in range(2)]); mdl.load_state_dict(sd); return mdl.eval()

def acc(Wd, n=2000, seed=123):
    mdl = to_model(Wd)
    return M.accuracy(mdl, M.PLUS, n=n, seed=seed), M.accuracy(mdl, M.MINUS, n=n, seed=seed)

def data(n, seed, op):
    r = np.random.default_rng(seed)
    a = r.integers(0, 1000, n); b = r.integers(0, 1000, n)
    if op == M.MINUS: a, b = np.maximum(a, b), np.minimum(a, b)
    return a, b, M.make(a, b, op).numpy()

def forward(Wd, idx):
    """float64 numpy forward pass returning residual streams / attention / hidden activations."""
    idx = np.asarray(idx); B_, T_ = idx.shape
    x = Wd['tok.weight'][idx] + Wd['pos.weight'][:T_]
    C = {'emb': x.copy()}
    for L in range(2):
        p = f'blocks.{L}.'
        h = ln(x, Wd[p + 'ln1.weight'], Wd[p + 'ln1.bias'])
        qkv = h @ Wd[p + 'qkv.weight'].T + Wd[p + 'qkv.bias']
        q, k, v = (qkv[..., i*d:(i+1)*d].reshape(B_, T_, NH, HD).transpose(0, 2, 1, 3) for i in range(3))
        s = q @ k.transpose(0, 1, 3, 2) / np.sqrt(HD) + np.triu(np.full((T_, T_), -np.inf), 1)
        s = s - s.max(-1, keepdims=True); a = np.exp(s); a /= a.sum(-1, keepdims=True)
        y = a @ v
        C[f'y{L}'] = y
        x = x + y.transpose(0, 2, 1, 3).reshape(B_, T_, d) @ Wd[p + 'proj.weight'].T + Wd[p + 'proj.bias']
        C[f'att{L}'] = a; C[f'mid{L}'] = x.copy()
        hid = np.maximum(ln(x, Wd[p + 'ln2.weight'], Wd[p + 'ln2.bias']) @ Wd[p + 'fc.weight'].T + Wd[p + 'fc.bias'], 0)
        C[f'hid{L}'] = hid
        x = x + hid @ Wd[p + 'out.weight'].T + Wd[p + 'out.bias']
        C[f'post{L}'] = x.copy()
    C['logits'] = ln(x, Wd['lnf.weight'], Wd['lnf.bias']) @ Wd['head.weight'].T
    return C

def orth_basis(Mt, tol=1e-9):
    u, s_, vt = np.linalg.svd(np.atleast_2d(Mt), full_matrices=False)
    return vt[s_ > tol * s_[0]]

def solve(rows, targets, exclude_rows):
    """least-norm r with rows.r = targets and r orthogonal to exclude_rows (pure linear algebra on weight-derived vectors)."""
    Bx = orth_basis(np.array(exclude_rows)); Pc = np.eye(d) - Bx.T @ Bx
    r = Pc @ np.linalg.lstsq(np.array(rows) @ Pc, targets, rcond=None)[0]
    return r, np.abs(np.array(rows) @ r - targets).max()

print('original B (plus acc, minus acc):', acc(W))

# =============================================================== 1. a private 'minus bus': dead subspace D
names = ['f', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9', 'P10', 'A0', 'A1', 'A2', 'Cw', 'FA0', 'FA1', 'FA2', 'FB0', 'FB1', 'FB2']
K_D = len(names)
_, _, S = data(4000, 1, M.PLUS)
C0 = forward(W, S[:, :11])
X = np.concatenate([C0[k].reshape(-1, d) for k in ['emb', 'mid0', 'post0', 'mid1', 'post1']])
X = X - X.mean(1, keepdims=True)
P1 = np.eye(d) - np.outer(one, one)
ev, evec = np.linalg.eigh(P1 @ (X.T @ X / len(X)) @ P1)
order = [i for i in range(d) if abs(evec[:, i] @ one) < 0.5]
Dbasis = evec[:, order[:K_D]]
print(f'D = {K_D} lowest-second-moment residual directions; moments {ev[order[0]]:.4f}..{ev[order[K_D-1]]:.4f} (mean eig {ev.mean():.2f})')
E = {nm: Dbasis[:, i] for i, nm in enumerate(names)}
PD = np.eye(d) - Dbasis @ Dbasis.T
W['tok.weight'] = W['tok.weight'] @ PD
W['pos.weight'] = W['pos.weight'] @ PD
for L in range(2):
    p = f'blocks.{L}.'
    for nm in ['proj', 'out']:
        W[p + nm + '.weight'] = PD @ W[p + nm + '.weight']; W[p + nm + '.bias'] = PD @ W[p + nm + '.bias']
print('  after removing D from all writes:', acc(W))

def blind(Wm, bvec, g, beta):
    Wn = Wm @ np.diag(g) @ PD @ np.diag(1 / g)
    return Wn, bvec + (Wm - Wn) @ beta
for L in range(2):
    p = f'blocks.{L}.'
    W[p + 'qkv.weight'], W[p + 'qkv.bias'] = blind(W[p + 'qkv.weight'], W[p + 'qkv.bias'], W[p + 'ln1.weight'], W[p + 'ln1.bias'])
    W[p + 'fc.weight'], W[p + 'fc.bias'] = blind(W[p + 'fc.weight'], W[p + 'fc.bias'], W[p + 'ln2.weight'], W[p + 'ln2.bias'])
gf, bf, Hd = W['lnf.weight'], W['lnf.bias'], W['head.weight']
Hn = Hd @ np.diag(gf) @ PD @ np.diag(1 / gf)
z = np.linalg.lstsq(Hn @ np.diag(gf) @ PD, Hd @ bf - Hn @ bf, rcond=None)[0]
W['lnf.bias'] = bf + np.diag(gf) @ PD @ z; W['head.weight'] = Hn
print('  after making all original reads blind to D (exact):', acc(W), ' head-bias repair err', np.abs(Hn @ W['lnf.bias'] - Hd @ bf).max())

# =============================================================== 2. layer 0
L0 = 'blocks.0.'
g1, b1 = W[L0 + 'ln1.weight'], W[L0 + 'ln1.bias']
Bm, H = 0.1, 1e3
W['tok.weight'][M.MINUS] = W['tok.weight'][M.PLUS] + Bm * E['f']          # '-' = '+' plus a tiny D-tag
fread = E['f'] / g1                                                          # fread.LN1(x) = f.xhat + const
fconst = fread @ b1
LN3 = ln(W['tok.weight'][M.MINUS] + W['pos.weight'][3], g1, b1)
f3 = E['f'] @ ((LN3 - b1) / g1)
sl = lambda kind, h: slice(kind * d + h * HD, kind * d + (h + 1) * HD)       # kind 0=q 1=k 2=v
def L0in(i, k):
    t = W['tok.weight'][i] + W['pos.weight'][k]
    return ln(t, g1, b1)
plus_inputs = np.array([L0in(i, k) for i in range(13) if i != M.MINUS for k in range(12)])
def keys0(h, X_): return X_ @ W[L0 + 'qkv.weight'][sl(1, h)].T + W[L0 + 'qkv.bias'][sl(1, h)]
def vals0(h, X_): return X_ @ W[L0 + 'qkv.weight'][sl(2, h)].T + W[L0 + 'qkv.bias'][sl(2, h)]
def null_dir(Mt):
    u, s_, vt = np.linalg.svd(Mt - Mt.mean(0), full_matrices=True); return vt[-1], s_[-1]

# 2a. head 3 = flag broadcaster: in minus mode every position >= 3 attends to pos 3 and receives H*f
h3 = 3
kap3, s1 = null_dir(keys0(h3, plus_inputs))      # key direction along which all plus-mode keys are constant
nu3, s2 = null_dir(vals0(h3, plus_inputs))       # value direction along which all plus-mode values are constant
print(f'L0 h3: constant key dir (sv {s1:.1e}), constant value dir (sv {s2:.1e})')
Qb = 20.0; Gk = 60.0 * np.sqrt(HD) / (Qb * f3)
W[L0 + 'qkv.bias'][sl(0, h3)] += Qb * kap3                     # same shift of every plus-mode score -> softmax unchanged
W[L0 + 'qkv.weight'][sl(1, h3)] += Gk * np.outer(kap3, fread)  # key boost exists only where f is present (pos 3, minus)
W[L0 + 'qkv.bias'][sl(1, h3)] -= Gk * kap3 * fconst
cnu = (vals0(h3, plus_inputs) @ nu3).mean()
Wo0 = W[L0 + 'proj.weight']
cols3 = slice(h3 * HD, (h3 + 1) * HD)
W[L0 + 'proj.bias'] += cnu * (Wo0[:, cols3] @ nu3)
W[L0 + 'qkv.bias'][sl(2, h3)] -= cnu * nu3
Gv = 1.0 / f3
W[L0 + 'qkv.weight'][sl(2, h3)] += Gv * np.outer(nu3, fread)
W[L0 + 'qkv.bias'][sl(2, h3)] -= Gv * nu3 * fconst
Wo0[:, cols3] = Wo0[:, cols3] + np.outer(H * E['f'] - Wo0[:, cols3] @ nu3, nu3)
print('  after L0 flag head:', acc(W))

# 2b. at pos 3 ('-'), heads 0,1,2 re-aim (minus mode only) at the a-digit positions: f-dependent query term
key_sets = {}
for h in range(3):
    key_sets[h] = {k: keys0(h, np.array([L0in(i, k) for i in range(10)])) for k in range(3)}
    key_sets[h][3] = keys0(h, LN3[None])
def margin(h, tgt, qdir):
    good = key_sets[h][tgt] @ qdir
    bad = np.concatenate([key_sets[h][k] @ qdir for k in range(4) if k != tgt])
    return good.min() - bad.max()
best = None
for perm in itertools.permutations(range(3)):
    qd = {}
    for h in range(3):
        tgt = perm[h]
        qq = key_sets[h][tgt].mean(0) - np.concatenate([key_sets[h][k] for k in range(4) if k != tgt]).mean(0)
        qd[h] = qq / np.linalg.norm(qq)
    mm = min(margin(h, perm[h], qd[h]) for h in range(3))
    if best is None or mm > best[0]: best = (mm, perm, qd)
mm, perm, qd = best
target_of = {h: perm[h] for h in range(3)}     # head -> a-position it reads at pos 3
print('pos-3 retargeting: head->position', target_of, ' min key margin along chosen query dir', round(mm, 3))
for h in range(3):
    G = 40.0 * np.sqrt(HD) / (f3 * margin(h, target_of[h], qd[h]))
    W[L0 + 'qkv.weight'][sl(0, h)] += G * np.outer(qd[h], fread)
    W[L0 + 'qkv.bias'][sl(0, h)] -= G * qd[h] * fconst
print('  after pos-3 retargeting:', acc(W))
am, bm, Sm = data(3000, 5, M.MINUS)
Cm = forward(W, Sm[:, :11])
for h in range(3):
    print(f'   minus: head {h} at pos3 attends pos {target_of[h]} with min weight {Cm["att0"][:, h, 3, target_of[h]].min():.6f}')
print('   minus: head 3 attention to pos3 (min over q>=3):', Cm['att0'][:, 3, 3:, 3].min())

# =============================================================== 3. exact linear readouts of the layer-0 residual (minus mode)
Wo0 = W[L0 + 'proj.weight']; bp0 = W[L0 + 'proj.bias']
def Ovec(h, i, k):
    xin = W['tok.weight'][i] + W['pos.weight'][k]
    return Wo0[:, h*HD:(h+1)*HD] @ (ln(xin, g1, b1) @ W[L0 + 'qkv.weight'][sl(2, h)].T + W[L0 + 'qkv.bias'][sl(2, h)])
def span_h(h):
    out = []
    for k in range(12):
        for i in range(13):
            if (i == M.MINUS) != (k == 3): continue
            out.append(Ovec(h, i, k))
    return out
Sh = {h: span_h(h) for h in range(3)}
o3 = Ovec(3, M.MINUS, 3)
Tok, Pos = W['tok.weight'].copy(), W['pos.weight'].copy()
base_excl = [one] + list(Dbasis.T) + [bp0, o3]
PI = {}
for j in range(3, 11):
    PI[j], res = solve(list(Pos), np.eye(12)[j], base_excl + list(Tok) + sum(Sh.values(), []))
rC, resC = solve(list(Tok), np.array([float(i) if i < 10 else 0. for i in range(13)]), base_excl + list(Pos) + sum(Sh.values(), []))
LA = {}
for h in range(3):
    al = target_of[h]; digit = 2 - al
    excl = [one] + list(Dbasis.T) + [bp0, o3, Tok[M.MINUS], Pos[3]] + [Ovec(h2, i, target_of[h2]) for h2 in range(3) if h2 != h for i in range(10)]
    LA[digit], res = solve([Ovec(h, i, al) for i in range(10)], np.arange(10.), excl)
    print(f'readout for a{digit} (head {h} -> pos {al}): resid {res:.1e}, norm {np.linalg.norm(LA[digit]):.2f}')
X0 = Cm['mid0']
dig = lambda v, i: (v // 10 ** i) % 10
print('check pi_j exact at positions>=3:', max(np.abs(X0[:, 3:] @ PI[j] - (np.arange(3, 11) == j)).max() for j in range(3, 11)))
own = Sm[:, :11].copy().astype(float); own[own >= 10] = 0
print('check own-digit readout exact at positions>=3:', np.abs(X0[:, 3:] @ rC - own[:, 3:]).max())
for i in range(3):
    print(f'check a{i} readout at pos 3:', np.abs(X0[:, 3] @ LA[i] - dig(am, i)).max())

# =============================================================== 4. MLP0 widening (all units gated by the minus flag)
g2, b2 = W[L0 + 'ln2.weight'], W[L0 + 'ln2.bias']
s_h = H / np.sqrt(d)               # in minus mode at positions>=3, LN2 xhat ~= x / s_h  (flag dominates the scale)
gf_ = E['f'] / H                   # gf_.x = 1 in minus mode (positions >= 3), 0 in plus mode
_, _, Sp = data(3000, 7, M.PLUS)
Cp = forward(W, Sp[:, :11])
def xhat(x, g, b):
    return (ln(x, g, b) - b) / g
XH0p = xhat(Cp['mid0'], g2, b2).reshape(-1, d)
rows0, bias0, outs0 = [], [], []
def add_unit(v_raw, b0, out_vec, g, b):
    u = v_raw * s_h
    w = u / g
    rows0.append(w); bias0.append(-w @ b + b0); outs0.append(out_vec)
def plus_max(v_raw, XHp):
    return np.abs(XHp @ (v_raw * s_h)).max()
G0 = 50.0
# passthrough pair: out = ReLU(z+Gam) - ReLU(Gam) = z  where Gam = G0 + K(gf.x - 1)  (open only in minus mode)
def passthrough(v_raw, out_dir, XHp, g, b, rows, bias, outs):
    K = 2 * plus_max(v_raw, XHp) + 3 * G0
    for vv, sgn in [(v_raw + K * gf_, 1.0), (K * gf_, -1.0)]:
        u = vv * s_h; w = u / g
        rows.append(w); bias.append(-w @ b + G0 - K); outs.append(sgn * out_dir)
    return K
Ks = []
for i in range(3):
    Ks.append(passthrough(LA[i], E[f'A{i}'], XH0p, g2, b2, rows0, bias0, outs0))
Ks.append(passthrough(rC, E['Cw'], XH0p, g2, b2, rows0, bias0, outs0))
# position indicators P_j (exact 0/1 via clipped pairs): z = Mp*(pi_j.x - 0.5) gated by flag
Mp, C_P = 20.0, 10.0
for j in range(3, 11):
    v = Mp * (PI[j] - 0.5 * gf_)
    K = 2 * plus_max(v, XH0p) + 4 * Mp
    for off, sgn in [(0.0, 1.0), (-1.0, -1.0)]:
        vv = v + K * gf_; u = vv * s_h; w = u / g2
        rows0.append(w); bias0.append(-w @ b2 - K + off); outs0.append(sgn * C_P * E[f'P{j}'])
    Ks.append(K)
print('MLP0: new units', len(rows0), ' largest gate constant', max(Ks))
p = L0
W[p + 'fc.weight'] = np.vstack([W[p + 'fc.weight'], np.array(rows0)])
W[p + 'fc.bias'] = np.concatenate([W[p + 'fc.bias'], np.array(bias0)])
W[p + 'out.weight'] = np.hstack([W[p + 'out.weight'], np.array(outs0).T])
print('  after MLP0 widening:', acc(W))
Cm = forward(W, Sm[:, :11]); Cp = forward(W, Sp[:, :11])
print('   plus mode: max |new MLP0 unit activation| =', np.abs(Cp['hid0'][..., 512:]).max())
P0 = Cm['post0']
for i in range(3):
    print(f'   minus: A{i} channel at pos3 err', np.abs(P0[:, 3] @ E[f'A{i}'] - dig(am, i)).max())
print('   minus: Cw channel err (pos>=3)', np.abs(P0[:, 3:] @ E['Cw'] - own[:, 3:]).max())
print('   minus: P codes err', max(np.abs(P0[:, 3:] @ E[f'P{j}'] - C_P * (np.arange(3, 11) == j)).max() for j in range(3, 11)))

# =============================================================== 5. layer 1: four heads fetch in minus mode
L1 = 'blocks.1.'
g1b, b1b = W[L1 + 'ln1.weight'], W[L1 + 'ln1.bias']
Cp = forward(W, Sp[:, :11])
yP = Cp['y1']            # B x h x T x 32 attention-weighted values, plus mode
def value_dims_to_free(h, n):
    Y = yP[:, h, 7:11].reshape(-1, HD)
    Cov = np.cov(Y.T); Wo = W[L1 + 'proj.weight'][:, h*HD:(h+1)*HD]
    ev_, evec_ = np.linalg.eigh(Cov)
    score = ev_ * np.linalg.norm(Wo @ evec_, axis=0) ** 2
    idx = np.argsort(score)[:n]
    return evec_[:, idx], score[idx]
plan = {2: ('P3', [('A0', 'FA0'), ('A1', 'FA1'), ('A2', 'FA2')]),
        0: ('P6', [('Cw', 'FB0')]), 1: ('P5', [('Cw', 'FB1')]), 3: ('P4', [('Cw', 'FB2')])}
# minus-mode compressed query constant (LN1 output ~ beta when the flag dominates)
for h, (tgt, chans) in plan.items():
    n = len(chans)
    Vfree, sc = value_dims_to_free(h, n)
    Qr = np.linalg.qr(np.hstack([Vfree, np.random.default_rng(h).standard_normal((HD, HD - n))]))[0]
    Qr[:, :n] = Vfree                                     # rotation whose first n columns are the freed dims
    Qr = np.linalg.qr(Qr)[0]; Qr[:, :n] *= np.sign(np.sum(Qr[:, :n] * Vfree, 0))
    R = Qr.T                                              # new value coords = R @ old
    vs = sl(2, h); cols = slice(h*HD, (h+1)*HD)
    W[L1 + 'qkv.weight'][vs] = R @ W[L1 + 'qkv.weight'][vs]; W[L1 + 'qkv.bias'][vs] = R @ W[L1 + 'qkv.bias'][vs]
    W[L1 + 'proj.weight'][:, cols] = W[L1 + 'proj.weight'][:, cols] @ R.T
    Ymean = (yP[:, h, 7:11].reshape(-1, HD) @ R.T).mean(0)
    for c, (src, dst) in enumerate(chans):
        W[L1 + 'proj.bias'] += W[L1 + 'proj.weight'][:, cols][:, c] * Ymean[c]   # keep the mean contribution
        rd = E[src] / g1b
        Gv1 = 1.0
        W[L1 + 'qkv.weight'][vs.start + c] = Gv1 * rd
        W[L1 + 'qkv.bias'][vs.start + c] = -Gv1 * rd @ b1b
        W[L1 + 'proj.weight'][:, h*HD + c] = (s_h / Gv1) * E[dst]      # fetched raw value = source code
    print(f'L1 head {h}: freed value dims (impact scores {sc}) -> fetch {chans} from position of {tgt}')
    # QK: minus-only boost toward the target position's P-code
    q0 = W[L1 + 'qkv.weight'][sl(0, h)] @ b1b + W[L1 + 'qkv.bias'][sl(0, h)]
    kap = np.random.default_rng(10 + h).standard_normal(HD); kap -= kap @ q0 / (q0 @ q0) * q0; kap /= np.linalg.norm(kap)
    gq = 3.0 / np.sqrt(d)                                          # |dQ| ~ 3 in minus mode
    gk = 40.0 * np.sqrt(HD) / (gq * np.sqrt(d) * (C_P / s_h))     # score add = 40 at the target
    W[L1 + 'qkv.weight'][sl(0, h)] += gq * np.outer(kap, E['f'] / g1b)
    W[L1 + 'qkv.bias'][sl(0, h)] -= gq * kap * ((E['f'] / g1b) @ b1b)
    W[L1 + 'qkv.weight'][sl(1, h)] += gk * np.outer(kap, E[tgt] / g1b)
    W[L1 + 'qkv.bias'][sl(1, h)] -= gk * kap * ((E[tgt] / g1b) @ b1b)
print('  after layer-1 fetch heads:', acc(W))
Cm = forward(W, Sm[:, :11])
for h, (tgt, chans) in plan.items():
    tp = int(tgt[1:])
    print(f'   minus: L1 head {h} attention to pos {tp} (min over q in 7..10): {Cm["att1"][:, h, 7:11, tp].min():.6f}')
M1 = Cm['mid1']
for i in range(3):
    print(f'   minus: FA{i} at pos 7..10 err', np.abs(M1[:, 7:11] @ E[f'FA{i}'] - dig(am, i)[:, None]).max(),
          f' FB{i} err', np.abs(M1[:, 7:11] @ E[f'FB{i}'] - dig(bm, i)[:, None]).max())

np.save('/tmp/_stage.npy', {'W': W, 'E': E, 'names': names, 'H': H}, allow_pickle=True)

# =============================================================== 6. MLP1 widening: digit = T mod 10 via step units
g2b, b2b = W[L1 + 'ln2.weight'], W[L1 + 'ln2.bias']
gfh = E['f'] / H
def Tvec(pos):
    e = lambda nm: E[nm]
    if pos == 7: return e('FA0') - e('FB0')
    if pos == 8: return e('FA1') - e('FB1') - (e('Cw') - e('FA0') + e('FB0')) / 10
    if pos == 9: return e('FA2') - e('FB2') - (e('Cw') - e('FA1') + e('FB1')) / 10
# logit-writing vectors U_d: lnf->head must rank digit d first
Hh = W['head.weight']; gl = W['lnf.weight']
Hc = Hh @ np.diag(gl) @ PD                              # head as a function of the (D-free) centred residual
def Uvec(dg):
    L = -np.ones(13) * 1.0; L[dg] = 1.0; L[10:] = -3.0
    u = np.linalg.lstsq(Hc, L, rcond=None)[0]
    u = PD @ (u - (u @ one) * one)
    return u / np.linalg.norm(u)
U = {dg: Uvec(dg) for dg in range(10)}
UMAG = 3000.0
rows1, bias1, outs1 = [], [], []
kap_s = 4.0
for pos in (7, 8, 9):
    Tv = Tvec(pos)
    Kp, beta0 = 400.0, 20.0
    for t in range(-9, 10):
        # fires (=1) iff T >= t - 0.45 ; position gate Kp*(P_pos/C_P - 1) ; beta0: robust 'off' in plus mode
        for off, sgn in [(0.0, 1.0), (-1.0, -1.0)]:
            v = kap_s * (Tv - (t - 0.45) * gfh) + Kp * (E[f'P{pos}'] / C_P - gfh) + beta0 * gfh
            u = v * s_h; w = u / g2b
            rows1.append(w); bias1.append(-w @ b2b - beta0 + off)
            outs1.append(sgn * UMAG * (U[t % 10] - U[(t - 1) % 10]))
# base: digit 0 (T=-10) at every flagged position (clipped)
for off, sgn in [(0.0, 1.0), (-1.0, -1.0)]:
    v = 30.0 * gfh; u = v * s_h; w = u / g2b
    rows1.append(w); bias1.append(-w @ b2b - 20.0 + off); outs1.append(sgn * UMAG * U[0])
# cancel the flag before the final LayerNorm
v = 1.0 * gfh; u = v * s_h; w = u / g2b
rows1.append(w); bias1.append(-w @ b2b); outs1.append(-H * E['f'])
print('MLP1: new units', len(rows1))
p = L1
W[p + 'fc.weight'] = np.vstack([W[p + 'fc.weight'], np.array(rows1)])
W[p + 'fc.bias'] = np.concatenate([W[p + 'fc.bias'], np.array(bias1)])
W[p + 'out.weight'] = np.hstack([W[p + 'out.weight'], np.array(outs1).T])
print('FINAL (n=2000, seed 123):', acc(W))
print('FINAL (n=10000, seed 999):', acc(W, n=10000, seed=999))
sd_out = {k: torch.tensor(v, dtype=torch.float32) for k, v in W.items()}
torch.save(sd_out, 'edited.pt')
print('saved edited.pt; MLP sizes', [sd_out[f'blocks.{i}.fc.weight'].shape[0] for i in range(2)])
