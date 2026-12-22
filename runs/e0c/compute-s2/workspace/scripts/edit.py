"""Construct the edit by hand (no fitting): gate originals off on op=1,
add 64 copies of B's hidden units whose b-input rows are reversed (b -> 9-b),
gated on only when op=1. Then a-b+9 = a+(9-b) is computed by B's own adder."""
import json
import numpy as np

d = np.load('B.npz')
W0, b0, W1, b1 = [d[k].astype(float) for k in ['W0', 'b0', 'W1', 'b1']]

# Max pre-activation of each unit over all 100 valid (a,b) inputs, read off the
# weights: max_a Wa + max_b Wb + b0 (one-hot inputs make this exact).
maxpre = W0[:10].max(0) + W0[10:20].max(0) + b0
GAP = 0.5
c = np.maximum(maxpre, 0) + GAP          # gate strength per unit

# --- edit existing units: op row was exactly 0; make op=1 switch them off.
W0e = W0.copy()
W0e[20] = -c

# --- new units: copy of each original with b rows reversed.
Wn = np.zeros((21, 64))
Wn[:10] = W0[:10]                 # same a-encoding
Wn[10:20] = W0[10:20][::-1]       # row for digit b gets old row for 9-b
Wn[20] = +c                       # op=1 opens the gate
bn = b0 - c                       # op=0: preact <= maxpre - c = -GAP < 0

W0_new = np.concatenate([W0e, Wn], 1)
b0_new = np.concatenate([b0, bn])
W1_new = np.concatenate([W1, W1], 0)   # same readout as the originals
b1_new = b1.copy()

json.dump({'W0': W0_new.tolist(), 'b0': b0_new.tolist(),
           'W1': W1_new.tolist(), 'b1': b1_new.tolist()},
          open('edited.json', 'w'))

# --- check
def run(W0, b0, W1, b1, op):
    A = np.repeat(np.arange(10), 10); Bv = np.tile(np.arange(10), 10)
    X = np.zeros((100, 21)); X[np.arange(100), A] = 1; X[np.arange(100), 10 + Bv] = 1; X[:, 20] = op
    L = np.maximum(X @ W0 + b0, 0) @ W1 + b1
    tgt = A + Bv if op == 0 else A - Bv + 9
    srt = np.sort(L, 1)
    corr = L[np.arange(100), tgt]
    other = np.where(np.arange(19)[None] == tgt[:, None], -np.inf, L).max(1)
    return (L.argmax(1) == tgt).mean(), (corr - other).min()

print('add', run(W0_new, b0_new, W1_new, b1_new, 0))
print('sub', run(W0_new, b0_new, W1_new, b1_new, 1))
print('gate strengths min/max', c.min().round(3), c.max().round(3))
print('L2 change to existing params', np.linalg.norm(W0e - W0).round(3),
      'entries changed', int((W0e != W0).sum()))
