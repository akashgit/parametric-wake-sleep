"""Construct the subtraction edit of B by hand (no gradients, no fitting to examples).
See report.md for the explanation."""
import torch, numpy as np, model
from common import *

sd = load_sd()
P = torch.load('P.pt')               # (32,128) private orthonormal directions, ⊥ embeddings, ⊥ ones
names = ['m', 'phi', 'l01', 'l02', 'l11', 'l12', 'l21', 'l22', 'cA0', 'cA1', 'cA2', 'tok',
         'n3', 'n4', 'n5', 'n6', 'n7', 'n8', 'n9', 'n10', 'pa0', 'pa1', 'pa2', 'pb', 'pb2']
CH = {n: P[i] for i, n in enumerate(names)}
H = 32
tokW, posW = sd['tok.weight'], sd['pos.weight']
VALID_TOK = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]

# ---------------------------------------------------------------- A. make P private
Pp = P.T @ P
for i in range(2):
    for n in ('proj', 'out'):
        W, b = sd[f'blocks.{i}.{n}.weight'], sd[f'blocks.{i}.{n}.bias']
        W -= Pp @ W; b -= Pp @ b
readers = [('blocks.0.qkv', 'blocks.0.ln1'), ('blocks.0.fc', 'blocks.0.ln2'),
           ('blocks.1.qkv', 'blocks.1.ln1'), ('blocks.1.fc', 'blocks.1.ln2')]
for lin, ln in readers:
    for e in P:
        ln_blind(sd[lin + '.weight'], sd[lin + '.bias'], sd[ln + '.weight'], sd[ln + '.bias'], e)
# head (no bias): blind weights, then fix the constant through lnf.bias
Wh, gf, bf = sd['head.weight'], sd['lnf.weight'], sd['lnf.bias']
const_old = Wh @ bf
for e in P:
    c = Wh @ (gf * e); Wh -= torch.outer(c, e / gf)
delta = torch.linalg.pinv(Wh) @ (const_old - Wh @ bf)
bf += delta

# ---------------------------------------------------------------- B. the '-' token
MU = 8.0
tokW[11] = tokW[10] + MU * CH['m']

# ---------------------------------------------------------------- C. block 0 attention
b0 = 'blocks.0.'
g1, be1 = sd[b0 + 'ln1.weight'], sd[b0 + 'ln1.bias']


def ln(x, gam, bet):
    mu = x.mean(-1, keepdim=True); v = ((x - mu) ** 2).mean(-1, keepdim=True)
    return (x - mu) / torch.sqrt(v + 1e-5) * gam + bet


def sigma(x):
    mu = x.mean(-1, keepdim=True); return torch.sqrt(((x - mu) ** 2).mean(-1) + 1e-5)


Wq, Wk, Wv = [sd[b0 + 'qkv.weight'][i * 128:(i + 1) * 128] for i in range(3)]
bq, bk, bv = [sd[b0 + 'qkv.bias'][i * 128:(i + 1) * 128] for i in range(3)]
Wo = sd[b0 + 'proj.weight']
sl = lambda h: slice(h * H, (h + 1) * H)
# all layer-0 inputs that can occur (token, position)
combos = [(t, j) for j in range(11) for t in
          (range(10) if j not in (3, 7) else ([10, 11] if j == 3 else [12]))]
X0 = torch.stack([tokW[t] + posW[j] for t, j in combos])
Y0 = ln(X0, g1, be1)
sig3m = sigma(tokW[11] + posW[3]).item()
cm = MU / sig3m                       # (m . x)/sigma at position 3 under '-'


def span_complement(vecs):
    U, s, Vt = torch.linalg.svd(torch.stack(vecs), full_matrices=True)
    r = int((s > 1e-9 * s[0]).sum())
    return Vt[r:]


def old_value_span(h):
    vs = [Wv[sl(h)] @ (g1 * (tokW[t] - tokW[t].mean())) for t in VALID_TOK]
    vs += [Wv[sl(h)] @ (g1 * (posW[j] - posW[j].mean())) for j in range(12)]
    vs += [Wv[sl(h)] @ be1 + bv[sl(h)]]
    return vs


def old_key_span(h):
    ks = [Wk[sl(h)] @ (g1 * (tokW[t] - tokW[t].mean())) for t in VALID_TOK]
    ks += [Wk[sl(h)] @ (g1 * (posW[j] - posW[j].mean())) for j in range(12)]
    ks += [Wk[sl(h)] @ be1 + bk[sl(h)]]
    return ks


def add_read(Wrows, brows, r, vec, gam, bet):
    w = r / gam
    Wrows += torch.outer(vec, w); brows -= vec * (w @ bet)


# --- C1. flag head HF: under '-' every position >=3 attends position 3 and receives F*phi
HF = 3
u = span_complement(old_key_span(HF))[0]
q_old = Y0 @ Wq[sl(HF)].T + bq[sl(HF)]
lam_q = 2 * (q_old @ u).abs().max().item() + 5
k_old = Y0 @ Wk[sl(HF)].T + bk[sl(HF)]
spread = ((q_old @ k_old.T).max() - (q_old @ k_old.T).min()).item() / H ** 0.5
lam_k = (60 + spread) * H ** 0.5 / (cm * (lam_q - (q_old @ u).abs().max().item()))
bq[sl(HF)] += lam_q * u
add_read(Wk[sl(HF)], bk[sl(HF)], CH['m'], lam_k * u, g1, be1)
eF = span_complement(old_value_span(HF))[0]
F_TARGET = 800.0
gF = F_TARGET / cm
add_read(Wv[sl(HF)], bv[sl(HF)], CH['m'], gF * eF, g1, be1)
WoH = Wo[:, sl(HF)]
WoH += torch.outer(CH['phi'] - WoH @ eF, eF)
print(f'flag head: lam_q {lam_q:.2f} lam_k {lam_k:.2f} gF {gF:.1f}')

# --- C2. heads 0,1,2: at position 3 under '-' attend a2,a1,a0 and carry digit lanes
tok_c = lambda t: tokW[t] - tokW[t].mean()
pos_c = lambda j: posW[j] - posW[j].mean()
rows_tok = [tokW[t] for t in VALID_TOK]
rows_pos = [posW[j] for j in range(12)]
ones = torch.ones(D)
r_dig = solve_functional(rows_tok + rows_pos + [ones], [float(t) if t < 10 else 0. for t in VALID_TOK] + [0.] * 12 + [0.], list(P))
r_ref = solve_functional(rows_tok + rows_pos + [ones], [1. if t < 10 else 0. for t in VALID_TOK] + [0.] * 12 + [0.], list(P))
OMEGA = 0.05
x3m = tokW[11] + posW[3]
y3m = ln(x3m, g1, be1)
for h, tgt in ((0, 0), (1, 1), (2, 2)):
    keys = {}
    for (t, j), y in zip(combos, Y0):
        if j <= 3 and not (j == 3 and t == 10):
            keys.setdefault(j, []).append(Wk[sl(h)] @ y + bk[sl(h)])
    # key at position 3 under '-' (after edits so far: head h's Wk is blind to m)
    keys[3] = [Wk[sl(h)] @ y3m + bk[sl(h)]]
    KT = torch.stack(keys[tgt]); KO = torch.cat([torch.stack(keys[j]) for j in keys if j != tgt])
    t_dir = KT.mean(0) - KO.mean(0); t_dir /= t_dir.norm()
    q3 = Wq[sl(h)] @ y3m + bq[sl(h)]
    diff_old = (q3 @ KT.T)[:, None] - (q3 @ KO.T)[None, :]
    diff_new = (t_dir @ KT.T)[:, None] - (t_dir @ KO.T)[None, :]
    assert diff_new.min() > 0, 'target keys not separable by mean direction'
    scale = (40 * H ** 0.5 + diff_old.abs().max()) / diff_new.min()
    add_read(Wq[sl(h)], bq[sl(h)], CH['m'], (scale / cm) * t_dir, g1, be1)
    comp = span_complement(old_value_span(h) + ([eF] if h == HF else []))
    e1, e2 = comp[0], comp[1]
    add_read(Wv[sl(h)], bv[sl(h)], r_dig, e1, g1, be1)
    add_read(Wv[sl(h)], bv[sl(h)], r_ref, e2, g1, be1)
    Woh = Wo[:, sl(h)]
    Woh += torch.outer(OMEGA * CH[f'l{h}1'] - Woh @ e1, e1)
    Woh += torch.outer(OMEGA * CH[f'l{h}2'] - Woh @ e2, e2)
    print(f'head {h}: pos-3 query scale {scale:.2f}, min margin (new) {diff_new.min():.3f}')

torch.save(sd, 'stageC.pt')
g = build_model(sd)
print('after C: add acc', acc(g, model.PLUS), 'min margins', margins(g, model.PLUS).min(0).values)

# ---------------------------------------------------------------- D. block 0 MLP widening
def minus_mid(seed, n):
    s = data(model.MINUS, n, seed)
    with torch.no_grad():
        x = g.tok(s[:, :11]) + g.pos(torch.arange(11))
        A = g.blocks[0].attn(x)
    return s, x + A, A


sD, xmD, AD = minus_mid(5, 3000)
A_old = AD[:, 3:11] - (AD[:, 3:11] @ P.T) @ P
means = [A_old[:, j].mean(0) for j in range(8)]
Ac = torch.cat([A_old[:, j] - means[j] for j in range(8)])
ev, V = torch.linalg.eigh(Ac.T @ Ac / len(Ac))
NOISE = list(P) + means + list(V[:, -45:].T)
rows_all = rows_tok + rows_pos + [ones]
r_tok = solve_functional(rows_all, [float(t) if t < 10 else 0. for t in VALID_TOK] + [0.] * 12 + [0.], NOISE)
r_pos = {}
for p in range(3, 11):
    tg = [0.] * 12; tg[p] = 1.
    r_pos[p] = solve_functional(rows_all, [0.] * 12 + tg + [0.], NOISE)
sigF = sigma(xmD[:, 3:]).mean().item()
g2, be2 = sd[b0 + 'ln2.weight'], sd[b0 + 'ln2.bias']
KAPPA = sigF / F_TARGET            # clamp height = KAPPA*F/sigma ~ 1
units = []                         # (residual functional r, out vector)


def clamp_pair(units, r_s, outv, ref):
    units.append((r_s, outv)); units.append((r_s - ref, -outv))


sig0max = sigma(X0).max().item()
LAM_A = 8 * sig0max * sigF / OMEGA
for h in range(3):
    for tau in np.arange(0.5, 9, 1.0):
        clamp_pair(units, LAM_A * (CH[f'l{h}1'] - tau * CH[f'l{h}2']), CH[f'cA{h}'], KAPPA * CH['phi'])
LAM_T = 1000.
for tau in np.arange(0.5, 9, 1.0):
    clamp_pair(units, LAM_T * (r_tok - (tau / F_TARGET) * CH['phi']), CH['tok'], KAPPA * CH['phi'])
LAM_P = 3000.
for p in range(3, 11):
    v = xmD[:, 3:11] @ r_pos[p]
    on = v[:, p - 3]; off = torch.cat([v[:, :p - 3], v[:, p - 2:]], 1)
    th = 0.5 * (on.min() + off.max()).item()
    print(f'pos code {p}: on-min {on.min():.3f} off-max {off.max():.3f} threshold {th:.3f}')
    clamp_pair(units, LAM_P * (r_pos[p] - (th / F_TARGET) * CH['phi']), CH[f'n{p}'], KAPPA * CH['phi'])


def widen(prefix, units, gam, bet, extra_bias=None):
    newW = torch.stack([r / gam for r, _ in units]); newb = -(newW @ bet)
    if extra_bias is not None: newb = newb + torch.as_tensor(extra_bias, dtype=newb.dtype)
    sd[prefix + 'fc.weight'] = torch.cat([sd[prefix + 'fc.weight'], newW])
    sd[prefix + 'fc.bias'] = torch.cat([sd[prefix + 'fc.bias'], newb])
    sd[prefix + 'out.weight'] = torch.cat([sd[prefix + 'out.weight'], torch.stack([o for _, o in units], 1)], 1)


# kill term: every gated unit gets  M*(phi/F - r_all).x/sigma, ~0 under '-', ~ -M under '+'
r_all = solve_functional(rows_all, [0.] * 12 + [1.] * 12 + [0.], NOISE)
v_all = xmD[:, 3:11] @ r_all
print('r_all under minus: min %.4f max %.4f' % (v_all.min(), v_all.max()))
sP = data(model.PLUS, 3000, 21)
with torch.no_grad():
    xp0 = g.tok(sP[:, :11]) + g.pos(torch.arange(11)); xp0 = (xp0 + g.blocks[0].attn(xp0)).reshape(-1, D)
print('r_all under plus: min %.4f' % (xp0 @ r_all).min())
killed = []
for i in range(0, len(units), 2):
    r1, o1 = units[i]; r2, o2 = units[i + 1]
    Smax = (xp0 @ r1).abs().max().item()
    M = 3.0 * Smax
    K = M * (CH['phi'] / F_TARGET - r_all)
    killed += [(r1 + K, o1), (r2 + K, o2)]
units = killed
widen(b0, units, g2, be2)
print('block0 new units', len(units))
torch.save(sd, 'stageD.pt')
g = build_model(sd)
print('after D: add acc', acc(g, model.PLUS), 'min margins', margins(g, model.PLUS).min(0).values)

# ---------------------------------------------------------------- E. block 1 attention (hijacked only under '-')
b1 = 'blocks.1.'
G1, Be1 = sd[b1 + 'ln1.weight'], sd[b1 + 'ln1.bias']
Wq1, Wk1, Wv1 = [sd[b1 + 'qkv.weight'][i * 128:(i + 1) * 128] for i in range(3)]
bq1, bk1, bv1 = [sd[b1 + 'qkv.bias'][i * 128:(i + 1) * 128] for i in range(3)]
Wo1 = sd[b1 + 'proj.weight']
sE = data(model.MINUS, 3000, 13)
cache = []
with torch.no_grad(): g(sE[:, :11], cache=cache)
x1m = cache[1]['resid']
sigF1 = sigma(x1m[:, 3:11]).mean().item()
print('sigma at block-1 LN1, positions>=3 under minus: %.3f (rel spread %.2e)' % (sigF1, (sigma(x1m[:, 3:11]).std() / sigF1).item()))
sp = data(model.PLUS, 3000, 14)
cache = []
with torch.no_grad(): g(sp[:, :11], cache=cache)
y_plus = ln(cache[1]['resid'][:, :11], G1, Be1).reshape(-1, D)
EPS_U, EPS_W, GLANE, OMEGA1 = 5.0, 200.0, 10.0, 0.1


def hijack(h, qk_pairs, lanes):
    """qk_pairs: list of (query-code channel, key-code channel) that should match.
    lanes: list of (source channel, output channel)."""
    cq = Wq1[sl(h)] @ Be1 + bq1[sl(h)]
    ck = Wk1[sl(h)] @ Be1 + bk1[sl(h)]
    # matching directions: orthonormal, orthogonal to the constant query/key parts
    basis = span_complement([cq, ck])
    for i, (qc, kc) in enumerate(qk_pairs):
        o = basis[i]
        add_read(Wq1[sl(h)], bq1[sl(h)], CH[qc], EPS_U * sigF1 * o, G1, Be1)
        add_read(Wk1[sl(h)], bk1[sl(h)], CH[kc], EPS_W * sigF1 * o, G1, Be1)
    # value lanes: value directions whose (centered) contribution to the head output is smallest.
    # B's content along them is removed (its mean is moved into proj.bias), so the lane is exactly
    # zero under '+', and is then reused to carry a private channel.
    V = y_plus @ Wv1[sl(h)].T + bv1[sl(h)]
    Vc = V - V.mean(0)
    ev, E = torch.linalg.eigh(Vc.T @ Vc / len(Vc))
    WoH1 = Wo1[:, sl(h)]
    cost = torch.tensor([ev[i] * (WoH1 @ E[:, i]).norm() ** 2 for i in range(H)])
    order = torch.argsort(cost)
    for i, (src, dst) in enumerate(lanes):
        e = E[:, order[i]]
        print(f'  head {h} lane {i}: removed output variance {cost[order[i]]:.2e}')
        sd[b1 + 'proj.bias'] += (WoH1 @ e) * (V.mean(0) @ e)
        Wv1[sl(h)] -= torch.outer(e, e @ Wv1[sl(h)]); bv1[sl(h)] -= e * (e @ bv1[sl(h)])
        add_read(Wv1[sl(h)], bv1[sl(h)], CH[src], GLANE * sigF1 * e, G1, Be1)
        WoH1 += torch.outer(OMEGA1 * CH[dst] - WoH1 @ e, e)


# head 0: from p=7,8,9 attend position 3 and copy all three a-digits
hijack(0, [('n7', 'n3'), ('n8', 'n3'), ('n9', 'n3')], [('cA0', 'pa0'), ('cA1', 'pa1'), ('cA2', 'pa2')])
# NOTE: three query codes share... each pair gets its own direction; key n3 is matched by all three
# head 1: p=7 -> b0 (pos 6), p=8 -> b1 (pos 5), p=9 -> b2 (pos 4); copy the token digit
hijack(1, [('n7', 'n6'), ('n8', 'n5'), ('n9', 'n4')], [('tok', 'pb')])
# head 2: p=7 -> itself ('=' has digit 0), p=8 -> b0 (pos 6), p=9 -> b1 (pos 5)
hijack(2, [('n7', 'n7'), ('n8', 'n6'), ('n9', 'n5')], [('tok', 'pb2')])
torch.save(sd, 'stageE.pt')
g = build_model(sd)
print('after E: add acc', acc(g, model.PLUS), 'min margins', margins(g, model.PLUS).min(0).values)

# ---------------------------------------------------------------- F. block 1 MLP widening: digit read-out
G2, Be2 = sd[b1 + 'ln2.weight'], sd[b1 + 'ln2.bias']
Wh, gf = sd['head.weight'], sd['lnf.weight']
R = []
for j in range(10):
    tgt = torch.zeros(13); tgt[j] = 1.0; tgt[10:] = -1.0
    A = torch.cat([Wh * gf, ones[None], P])          # rows: Wh(gf*R) , 1.R , P.R
    rhs = torch.cat([tgt, torch.zeros(1 + len(P))])
    R.append(torch.linalg.pinv(A) @ rhs)
R = torch.stack(R)
LOUT = 5 * F_TARGET / R.norm(dim=1).max().item()
Rv = lambda v: R[v % 10] if -10 <= v <= 9 else torch.zeros(D)
# Z_k in digit units; a2,a1,a0 live in pa0,pa1,pa2
zfun = {7: CH['pa2'] - CH['pb'] + 0.1 * (-CH['pb2']) - 0.1 * CH['tok'],
        8: CH['pa1'] - CH['pb'] + 0.1 * (CH['pa2'] - CH['pb2']) - 0.1 * CH['tok'],
        9: CH['pa0'] - CH['pb'] + 0.1 * (CH['pa1'] - CH['pb2']) - 0.1 * CH['tok']}
LAM_B = sigF1                      # slope ~1 per digit after LN (sigma ~ sigF1)
units1 = []
for p, z in zfun.items():
    for t in range(-11, 11):
        # +sigF1*n_p and bias -1 cancel under '-' at p; under '+' everything is 0 and the bias keeps units off
        r_s = LAM_B * (z - (t + 0.05) * CH[f'n{p}']) + sigF1 * CH[f'n{p}']
        units1.append((r_s, LOUT * (Rv(t + 1) - 2 * Rv(t) + Rv(t - 1))))
units1.append((1.5 * sigF1 * CH['n10'], LOUT * R[0]))      # c3 = 0 for a >= b
widen(b1, units1, G2, Be2, extra_bias=[-1.0] * (len(units1) - 1) + [-0.5])
print('block1 new units', len(units1))
torch.save(sd, 'stageF.pt')
g = build_model(sd)
print('after F (float64): add acc', acc(g, model.PLUS), ' sub acc', acc(g, model.MINUS))
torch.save({k: v.float() for k, v in sd.items()}, 'edited.pt')
