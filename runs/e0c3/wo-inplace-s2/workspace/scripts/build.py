"""Construct edited.pt by weight algebra only (no forward passes on sequences).
All '-'-mode quantities are functions of single (token, position) embeddings plus designed constants."""
import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
import copy, torch
WS = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/'
E = copy.deepcopy(sd)          # edited weights (float64 numpy)
MINUS, PLUS, EQ = 11, 10, 12
sqrt32 = np.sqrt(32.0)

def lnfun(x, w, b):
    xc = x - x.mean(-1, keepdims=True); s = np.sqrt((xc ** 2).mean(-1, keepdims=True) + 1e-5)
    return xc / s * w + b

# ---------------------------------------------------------------- directions
N = np.load(WS + 'scripts/null_dirs.npy')            # 128x11, exactly orthogonal to every '+'-mode write before MLP0, and to 1
P0 = sd['blocks.0.proj.weight']; Pinv = np.linalg.inv(P0)
ev, evec = np.linalg.eigh(N.T @ Pinv.T @ Pinv @ N)
n2 = N @ evec[:, 0]                                    # dominance / MLP0-off flag (best conditioned)
Nr = N @ evec[:, 1:]                                   # remaining 10 dims
out0 = sd['blocks.0.out.weight']; P1 = sd['blocks.1.proj.weight']
Cc = Nr.T @ (out0 @ out0.T + P1 @ P1.T) @ Nr + 1e-3 * Nr.T @ Pinv.T @ Pinv @ Nr
e2, v2 = np.linalg.eigh(Cc)
nf = Nr @ v2[:, 0]                                     # exact '-' flag channel (projected out downstream)
Nr2 = Nr @ v2[:, 1:]
bias_sum = sd['blocks.0.out.bias'] + sd['blocks.1.proj.bias']
psi = Nr2 @ (Nr2.T @ bias_sum); P_0 = np.linalg.norm(psi); psi /= P_0   # reference channel, + mode value = P_0
print('P_0 =', P_0, ' |P0^-1 nf| =', np.linalg.norm(Pinv @ nf), ' |P0^-1 n2| =', np.linalg.norm(Pinv @ n2))
for v in (nf, psi, n2):
    assert abs(v.sum()) < 1e-9
print('orthogonality', nf @ psi, nf @ n2, psi @ n2)

F_N = 20.0      # flag magnitude in '-' mode
F_D = 200.0     # dominance magnitude in '-' mode
K = F_N * nf + F_D * n2      # attention-output vector written by the '-' sink at b / answer positions

# ---------------------------------------------------------------- block 0
w0, b0 = L(0, 'ln1')
Wq0, bq0, Wk0, bk0, Wv0, bv0 = qkv(0)
tc = tok - tok.mean(1, keepdims=True); pc = pos - pos.mean(1, keepdims=True)
S = np.vstack([w0 * tc[[t for t in range(13) if t != MINUS]], w0 * pc, b0[None]])   # span of all '+' LN1 outputs
Q_, R_ = np.linalg.qr(S.T)                         # orthonormal basis of span S
def outside_S(v): return v - Q_ @ (Q_.T @ v)

tok_minus = F_N * nf + F_D * n2                      # new '-' embedding (pure '-'-only directions)
E['tok.weight'] = tok.copy(); E['tok.weight'][MINUS] = tok_minus
nm = lnfun(tok_minus + pos[3], w0, b0)               # normalised '-' embedding at position 3
u = outside_S(nm); uu = u @ u
print('|u_perp| =', np.sqrt(uu), ' |nemb(-,3)| =', np.linalg.norm(nm))

def nemb0(t, p): return lnfun(tok[t] + pos[p], w0, b0)
def q0(h, t, p):  s = slice(32*h, 32*h+32); return Wq0[s] @ nemb0(t, p) + bq0[s]
def k0(h, t, p):  s = slice(32*h, 32*h+32); return Wk0[s] @ nemb0(t, p) + bk0[s]
def v0(h, t, p):  s = slice(32*h, 32*h+32); return Wv0[s] @ nemb0(t, p) + bv0[s]
def toks(p): return [EQ] if p == 7 else list(range(10))

# sink key: every b-query (4,5,6) and answer query (7..10) must put ~all attention on '-'
SINK_MARGIN = 40.0
kminus = []
for h in range(4):
    Qs, Mx = [], []
    for p in range(4, 11):
        for t in toks(p):
            q = q0(h, t, p); Qs.append(q)
            mx = max(q @ k0(h, t2, p2) for p2 in range(p + 1) if p2 != 3 for t2 in (toks(p2) if p2 != p else [t]))
            Mx.append(mx)
    Qs = np.array(Qs); Mx = np.array(Mx)
    # LP: max t s.t. Qs d >= t, |d|_inf <= 1
    from scipy.optimize import linprog
    nq = len(Qs)
    c = np.zeros(33); c[-1] = -1
    A = np.hstack([-Qs, np.ones((nq, 1))]); bb = np.zeros(nq)
    res = linprog(c, A_ub=A, b_ub=bb, bounds=[(-1, 1)] * 32 + [(None, None)])
    d = res.x[:32]; proj = Qs @ d
    assert proj.min() > 0, (h, proj.min())
    M = ((Mx + SINK_MARGIN * sqrt32) / proj).max()
    kminus.append(M * d)
    print('head', h, 'sink: min q.d', proj.min().round(3), '|d|', np.linalg.norm(d).round(2), 'scale', M.round(1))
kminus = np.array(kminus)

# '-' values: sum_h P0_h v_h = K
vfull = Pinv @ K
vminus = vfull.reshape(4, 32)
print('|v_minus| per head', np.linalg.norm(vminus, axis=1).round(1))

# position-3 query: heads 0,1,2 read a2 (pos0), a1 (pos1), a0 (pos2); head 3 reads itself
READ_MARGIN = 40.0
q3 = []
for h in range(4):
    if h == 3:
        q3.append(kminus[3] / np.linalg.norm(kminus[3]) * 5.0); continue
    tgt = h
    Kt = np.array([k0(h, d, tgt) for d in range(10)])
    Ko = np.array([k0(h, d, p) for p in range(3) if p != tgt for d in range(10)])
    km = kminus[h] / np.linalg.norm(kminus[h])
    w = Kt.mean(0) - Ko.mean(0)
    w = w - (w @ km) * km
    w = w / np.linalg.norm(w)
    # simple LP-free refinement: maximise min margin by gradient-free rescaling of a mix with -km
    best = None
    for beta in [0.0, 0.1, 0.3, 0.6, 1.0, 2.0]:
        dirn = w - beta * km; dirn /= np.linalg.norm(dirn)
        m_t = (Kt @ dirn).min(); m_o = max((Ko @ dirn).max(), kminus[h] @ dirn)
        if best is None or m_t - m_o > best[0]: best = (m_t - m_o, dirn)
    gap, dirn = best
    assert gap > 0, (h, gap)
    scale = READ_MARGIN * sqrt32 / gap
    q3.append(dirn * scale)
    print('head', h, 'pos3 read margin per unit', gap.round(3), 'scale', scale.round(1))
q3 = np.array(q3)

for h in range(4):
    s = slice(32*h, 32*h+32)
    cur_q = Wq0[s] @ nm + bq0[s]; cur_k = Wk0[s] @ nm + bk0[s]; cur_v = Wv0[s] @ nm + bv0[s]
    E['blocks.0.qkv.weight'][s] += np.outer(q3[h] - cur_q, u) / uu
    E['blocks.0.qkv.weight'][128 + 32*h:128 + 32*h + 32] += np.outer(kminus[h] - cur_k, u) / uu
    E['blocks.0.qkv.weight'][256 + 32*h:256 + 32*h + 32] += np.outer(vminus[h] - cur_v, u) / uu

# check: '+' inputs untouched
Wd = E['blocks.0.qkv.weight'] - sd['blocks.0.qkv.weight']
print('max |dW . s| over + inputs:', np.abs(Wd @ S.T).max())

# exact '-'-mode residuals after block-0 attention (single-token level)
pb0 = sd['blocks.0.proj.bias']
def x_after_attn0_bans(t, p):   # b positions 4..6 and answer positions 7..10
    return tok[t] + pos[p] + K + pb0
a_feat = {}   # a_feat[j][d] = P0_h v_h(d, pos j) written into position 3, j = 0,1,2 (head j)
for j in range(3):
    a_feat[j] = np.array([P0[:, 32*j:32*j+32] @ v0(j, d, j) for d in range(10)])
self3 = P0[:, 96:128] @ vminus[3]
def x3_after_attn0(a):  # a = (a2, a1, a0)
    return tok_minus + pos[3] + sum(a_feat[j][a[j]] for j in range(3)) + self3 + pb0

# verify attention sharpness at pos 3 and sinks (score margins), all single-token
def scoresE(h, qvec, keys):
    return np.array([qvec @ k for k in keys]) / sqrt32
worst = 1e9
for h in range(3):
    for d in range(10):
        st = q3[h] @ k0(h, d, h) / sqrt32
        others = [q3[h] @ k0(h, d2, p) / sqrt32 for p in range(3) if p != h for d2 in range(10)] + [q3[h] @ kminus[h] / sqrt32]
        worst = min(worst, st - max(others))
print('pos-3 read worst margin (logits):', round(worst, 2))
worst = 1e9
for h in range(4):
    for p in range(4, 11):
        for t in toks(p):
            q = q0(h, t, p)
            sm = q @ kminus[h] / sqrt32
            mx = max(q @ k0(h, t2, p2) / sqrt32 for p2 in range(p + 1) if p2 != 3 for t2 in (toks(p2) if p2 != p else [t]))
            worst = min(worst, sm - mx)
print('sink worst margin (logits):', round(worst, 2))

np.savez(WS + 'scripts/stage1.npz', nf=nf, psi=psi, n2=n2, P_0=P_0, K=K, tok_minus=tok_minus, self3=self3,
         a0f=a_feat[0], a1f=a_feat[1], a2f=a_feat[2])
import pickle
pickle.dump(E, open(WS + 'scripts/E_stage1.pkl', 'wb'))
