"""Step A/B: subspaces and layer-0 design (exact for '+' runs)."""
import sys, pickle; sys.path.insert(0, '/tmp/w')
from common import *
from scipy.optimize import linprog
from scipy.linalg import null_space

w1, b1 = sd['blocks.0.ln1.weight'], sd['blocks.0.ln1.bias']
w2, b2 = sd['blocks.0.ln2.weight'], sd['blocks.0.ln2.bias']
Wq, Wk, Wv, bq, bk, bv = qkv(0)
Wo, bo = sd['blocks.0.proj.weight'], sd['blocks.0.proj.bias']
one = np.ones(128)

used = []
for p in range(12):
    toks = [10] if p == 3 else ([12] if p == 7 else range(10))
    for t in toks: used.append((t, p))
LN1 = dict(((t, p), ln(T[t] + P[p], w1, b1)) for t, p in used)

# F: complement of span of used LN1 outputs (Delta on F leaves every '+'-run input untouched)
Xu = np.array(list(LN1.values()))
F = null_space(Xu, rcond=1e-10)            # 128 x 106
print('F dim', F.shape[1])

def img(h, t, p):  # head-h attention-value output (through proj) for a key token at position p
    sl = slice(32*h, 32*h+32)
    return Wo[:, sl] @ (Wv[sl] @ ln(T[t] + P[p], w1, b1) + bv[sl])

S0v = [T[t] + P[p] for t, p in used] + [bo] + [img(h, t, p) for h in range(4) for t, p in used]
S0v = np.array(S0v)
S0perp = null_space(S0v, rcond=1e-10)       # 128 x 18
print('S0perp dim', S0perp.shape[1])
N0 = S0perp @ null_space(np.array([S0perp.T @ one, S0perp.T @ (b2 / w2)]))   # also centred & LN2-bias-neutral
print('N0 dim', N0.shape[1])

# ---------- layer-0 key for '-' at pos 3: attended (share ~1) by every query at pos 4..10, every head ----------
def q0(h, t, p):
    sl = slice(32*h, 32*h+32); return Wq[sl] @ ln(T[t] + P[p], w1, b1) + bq[sl]
def k0(h, t, p):
    sl = slice(32*h, 32*h+32); return Wk[sl] @ ln(T[t] + P[p], w1, b1) + bk[sl]
def toks_at(p):
    return [10] if p == 3 else ([12] if p == 7 else list(range(10)))

kdes = []
for h in range(4):
    Qs, nat = [], []
    for p in range(4, 11):
        for t in toks_at(p):
            q = q0(h, t, p); Qs.append(q)
            nat.append(max(q @ k0(h, t2, p2) for p2 in range(p + 1) if p2 != 3 for t2 in toks_at(p2)) / np.sqrt(32))
    Qs = np.array(Qs) / np.sqrt(32); nat = np.array(nat)
    # maximise m s.t. Qs k - nat >= m * s  where scale fixed by box |k_i|<=Kmax
    Kmax = 60.0
    c = np.zeros(33); c[-1] = -1
    A = np.hstack([-Qs, np.ones((len(Qs), 1))]); bvec = -nat
    res = linprog(c, A_ub=A, b_ub=bvec, bounds=[(-Kmax, Kmax)] * 32 + [(None, None)])
    k = res.x[:32]
    print('head', h, 'pos3 key margin over natural (min over 61 queries): %.1f  |k|=%.0f' % (res.x[-1], np.linalg.norm(k)))
    kdes.append(k)

pickle.dump(dict(F=F, S0perp=S0perp, N0=N0, kdes=kdes), open('/tmp/w/stA.pkl', 'wb'))
