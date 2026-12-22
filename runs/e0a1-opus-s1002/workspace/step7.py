import json, numpy as np, sys
from scipy.optimize import linprog
# Broyden-updated local step for one class using localJ.json and subsequent result files.
# usage: step7.py cls tr1,tr2 results...
s = int(sys.argv[1]); trs = [float(t) for t in sys.argv[2].split(',')]
x0, l0, J = [np.array(a) for a in json.load(open('localJ.json'))[str(s)]]
H = [(x0, l0)]
for fn in sys.argv[3:]:
    d = json.load(open(fn))
    for c, v, o in zip(d['idx'], d['vecs'], d['out']):
        if c == s: H.append((np.array(v), np.array(o['logits'])))
for xb, lb in H[1:]:
    dx = xb - x0; dl = lb - l0 - J.T @ dx
    J = J + np.outer(dx, dl) / (dx @ dx)  # secant update relative to anchor
def marg(l): return l[s] - np.max(np.delete(l, s))
xb, lb = max(H, key=lambda p: marg(p[1]))
print('anchor margin', marg(lb))
V = []
for tr in trs:
    A = []; b = []
    for c in range(19):
        if c == s: continue
        g = J[:, s] - J[:, c]
        A.append(np.concatenate([-g, [1.0]])); b.append(lb[s] - lb[c])
    cvec = np.zeros(17); cvec[-1] = -1
    bnds = [(max(-3, xb[i] - tr) - xb[i], min(3, xb[i] + tr) - xb[i]) for i in range(16)] + [(None, None)]
    r = linprog(cvec, A_ub=np.array(A), b_ub=np.array(b), bounds=bnds)
    print('tr', tr, 'pred', round(r.x[-1], 2))
    V.append((xb + r.x[:16]).tolist())
json.dump(V, open('cand.json', 'w')); json.dump([s] * len(V), open('cand_idx.json', 'w'))
