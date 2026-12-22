import numpy as np, json
d = np.load('B.npz')
W0, b0, W1, b1 = [d[k].astype(float).copy() for k in ('W0', 'b0', 'W1', 'b1')]
W0o, b0o, W1o, b1o = W0.copy(), b0.copy(), W1.copy(), b1.copy()

P, Q = 20, 51          # repurposed (most redundant, linear-in-sum style) units
others = [j for j in range(64) if j not in (P, Q)]

# 1) Gate addition units off when op=1: op weight = -(max pre-activation over all 100 inputs + 0.25)
#    (max pre-activation is analytic: max_a W0[a,j] + max_b W0[10+b,j] + b0[j])
for j in others:
    mx = W0[:10, j].max() + W0[10:20, j].max() + b0[j]
    W0[20, j] = -(max(mx, 0) + 0.25)

# Readout target (op=1): logit_c = b1_c + s*(c'*d' - c'^2/2),  c'=c-9, d'=a-b in -9..9
#   = b1_c + s*(d'^2/2 - (c'-d')^2/2): peaked at c'=d', neighbour gap s/2.
#   Must beat b1 between neighbouring classes: margin >= s/2 - max_c |b1_c - b1_{c±1}|
adj = np.abs(np.diff(b1)).max()
s = 2 * (adj + 2.0)
cp = np.arange(19) - 9.0
uP = cp / 2 - cp**2 / 36          # readout per unit of h_P/t
uQ = -cp / 2 - cp**2 / 36
# Pair: h_P = t*(9 + a - b), h_Q = t*(9 - a + b) when op=1; both 0 when op=0.
#   h_P - h_Q = 2t*d',  h_P + h_Q = 18t  ->  (s/t)(uP h_P + uQ h_Q) = s(c'd' - c'^2/2).
# Off-switch at op=0: pre = t*(9 +- (a-b)) - M <= -t  with  M = 19t.
k = np.arange(10.0)
colP = np.concatenate([k, -k, [19.0]]); biasP = 9.0 - 19.0
colQ = np.concatenate([-k, k, [19.0]]); biasQ = 9.0 - 19.0
# scale t chosen in closed form to minimise ||dW0||^2+||db0||^2+||dW1||^2 (uses weights only)
nin = np.sqrt(colP @ colP + biasP**2 + colQ @ colQ + biasQ**2)
nout = s * np.sqrt(uP @ uP + uQ @ uQ)
t = np.sqrt(nout / nin)
W0[:, P] = t * colP; b0[P] = t * biasP
W0[:, Q] = t * colQ; b0[Q] = t * biasQ
W1[P] = s / t * uP
W1[Q] = s / t * uQ
print('t', t)

json.dump({'W0': W0.tolist(), 'b0': b0.tolist(), 'W1': W1.tolist(), 'b1': b1.tolist()}, open('edited.json', 'w'))
print('max adjacent b1 diff', adj, 's', s)
print('change norms: W0', np.linalg.norm(W0 - W0o), 'b0', np.linalg.norm(b0 - b0o), 'W1', np.linalg.norm(W1 - W1o))
print('W1 change excluding P,Q rows', np.linalg.norm(np.delete(W1 - W1o, [P, Q], 0)))
print('op-gate weights range', W0[20, others].min(), W0[20, others].max())
