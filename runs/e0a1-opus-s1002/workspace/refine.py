import json, numpy as np, sys
from scipy.optimize import linprog
# Refine each class vector: per-class linear model anchored at best probed point,
# Jacobian = global J + Broyden rank-1 updates from that class's probe history.
# usage: refine.py tr results(order: r2 r3 ...) -> writes cand.json
L = np.array(json.load(open('r1_logits.json')))
P = L[1:17]; M = L[17:33]; J0 = (P - M) / 4
tr = float(sys.argv[1])
hist = {s: [] for s in range(19)}  # (x, logits) of probes designed for s
allpts = []
for fn in sys.argv[2:]:
    d = json.load(open(fn))
    idx = d['idx']
    for s, v, o in zip(idx, d['vecs'], d['out']):
        hist[s].append((np.array(v), np.array(o['logits'])))
        allpts.append((np.array(v), np.array(o['logits'])))
def marg(l, s): return l[s] - np.max(np.delete(l, s))
new = []; newidx = []; best = {}
for s in range(19):
    # best over all points
    bx, bl = max(allpts, key=lambda p: marg(p[1], s))
    best[s] = bx.tolist()
    m = marg(bl, s)
    J = J0.copy()
    H = hist[s]
    for (xa, la), (xb, lb) in zip(H[:-1], H[1:]):
        dx = xb - xa; dl = lb - la
        J += np.outer(dx, dl - J.T @ dx) / (dx @ dx)
    print(s, 'best margin', round(m, 3), 'n hist', len(H))
    if m >= 1.6: continue
    x0, l0 = bx, bl
    A = []; b = []
    for c in range(19):
        if c == s: continue
        g = J[:, s] - J[:, c]
        A.append(np.concatenate([-g, [1.0]])); b.append(l0[s] - l0[c] - g @ x0)
    cvec = np.zeros(17); cvec[-1] = -1
    bnds = [(max(-3, x0[i] - tr), min(3, x0[i] + tr)) for i in range(16)] + [(None, None)]
    r = linprog(cvec, A_ub=np.array(A), b_ub=np.array(b), bounds=bnds)
    new.append(r.x[:16].tolist()); newidx.append(s)
print('refining', newidx)
json.dump(new, open('cand.json', 'w')); json.dump(newidx, open('cand_idx.json', 'w'))
json.dump({str(s): best[s] for s in best}, open('best.json', 'w'))
