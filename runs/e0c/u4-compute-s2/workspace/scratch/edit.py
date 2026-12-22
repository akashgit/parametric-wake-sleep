import numpy as np, json
d = np.load('B.npz'); W0, b0, W1, b1 = [d[k].astype(float) for k in ['W0', 'b0', 'W1', 'b1']]
c = np.arange(19)

def fwd(W0, b0, W1, b1, op):
    X = np.array([np.r_[np.eye(10)[a], np.eye(10)[b], op] for a in range(10) for b in range(10)])
    return np.maximum(X @ W0 + b0, 0) @ W1 + b1

def report(L, y, name):
    m = L[range(100), y] - np.where(np.eye(19)[y] > 0, -np.inf, L).max(1)
    print(name, 'acc', (L.argmax(1) == y).mean(), 'min margin %.3f' % m.min())

yadd = np.array([a + b for a in range(10) for b in range(10)])
ysub = np.array([a - b + 9 for a in range(10) for b in range(10)])

# Interference budget: with op=1 the old units see the same input as op=0 (op row of W0 is all zero),
# so their logits are exactly the addition logits. Worst-case advantage of a wrong class over the target t:
Lold = fwd(W0, b0, W1, b1, 1)
assert np.allclose(Lold, fwd(W0, b0, W1, b1, 0))
D = max((Lold[i] - Lold[i, ysub[i]]).max() for i in range(100))
print('max old-logit advantage of a wrong class over a-b+9: %.3f' % D)

# Analytic edit (no fitting): two new units.
s = 22.0     # readout scale; guaranteed margin >= s - D
M = 20.0     # gate strength: > 18 so unit 1 is off for every op=0 input
w0_new = np.zeros((21, 2)); b0_new = np.zeros(2)
w0_new[:10, 0] = np.arange(10)          # +a
w0_new[10:20, 0] = 9 - np.arange(10)    # +(9-b)
w0_new[20, 0] = M; b0_new[0] = -M       # gated by op
w0_new[20, 1] = 1.0                     # h2 = op
W1_new = np.stack([2 * s * c, -s * c ** 2])   # logit_c += s*(2ct - c^2) = s*(t^2 - (t-c)^2)

E0 = np.hstack([W0, w0_new]); Eb0 = np.r_[b0, b0_new]; E1 = np.vstack([W1, W1_new])
report(fwd(E0, Eb0, E1, b1, 0), yadd, 'add')
report(fwd(E0, Eb0, E1, b1, 1), ysub, 'sub')
print('add logits identical to original:', np.array_equal(fwd(E0, Eb0, E1, b1, 0), fwd(W0, b0, W1, b1, 0)))
json.dump({'W0': E0.tolist(), 'b0': Eb0.tolist(), 'W1': E1.tolist(), 'b1': b1.tolist()}, open('edited.json', 'w'))
