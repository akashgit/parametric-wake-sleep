import numpy as np, json
d = np.load('w0.npz'); W0, b0 = d['W0'], d['b0']
d = np.load('w1.npz'); W1, b1 = d['W1'], d['b1']
A, B = W0[:10], W0[10:20]
maxpre = A.max(0) + B.max(0) + b0            # largest pre-activation any one-hot input can give
X = []
for op in (0, 1):
    for a in range(10):
        for b in range(10):
            x = np.zeros(21); x[a] = 1; x[10 + b] = 1; x[20] = op; X.append(x)
X = np.array(X)
tgt = np.array([a + b for a in range(10) for b in range(10)] + [a - b + 9 for a in range(10) for b in range(10)])

def run(W0n, b0n, W1n, b1n):
    Lg = np.maximum(X @ W0n + b0n, 0) @ W1n + b1n
    m = np.array([Lg[k, tgt[k]] - np.delete(Lg[k], tgt[k]).max() for k in range(200)])
    return (Lg.argmax(1) == tgt)[:100].mean(), (Lg.argmax(1) == tgt)[100:].mean(), m[:100].min(), m[100:].min()

G = np.maximum(maxpre, 0) + 1.0              # per-unit gate strength
# copy unit j: a-weights A_j, b-weights reversed B_j[9-b], op weight +G_j, bias b0_j - G_j
Wc = np.zeros((21, 64)); Wc[:10] = A; Wc[10:20] = B[::-1]; Wc[20] = G; bc = b0 - G

# Option A: gate originals off at op=1 via op row (-G_j)
W0A = W0.copy(); W0A[20] -= G
print('A:', run(np.c_[W0A, Wc], np.r_[b0, bc], np.r_[W1, W1], b1), 'max |delta|', G.max(), 'mean', G.mean())

# Option B: no change to existing weights; 63 copies scaled S + constant unit carrying S*b1
for S in (5, 10, 20):
    best = None
    for drop in range(64):
        keep = [j for j in range(64) if j != drop]
        Wn = np.c_[W0, Wc[:, keep], np.eye(21)[20][:, None]]; bn = np.r_[b0, bc[keep], 0.0]
        W1n = np.r_[W1, S * W1[keep], (S * b1)[None]]
        r = run(Wn, bn, W1n, b1)
        if best is None or min(r[2], r[3]) > min(best[1][2], best[1][3]): best = (drop, r)
    print('B S=%d' % S, best)
