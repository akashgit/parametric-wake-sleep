import json, numpy as np, sys
from scipy.optimize import linprog
# From FD batch (anchor + 16 perturbations per class) compute local Jacobian and LP step.
# usage: localstep.py fdresults.json tr1,tr2,...  -> candidates for each class at each trust radius
d = json.load(open(sys.argv[1])); trs = [float(t) for t in sys.argv[2].split(',')]
X = np.array(d['vecs']); Lg = np.array([o['logits'] for o in d['out']]); idx = d['idx']
V = []; I = []; Js = {}
for k in range(0, len(idx), 17):
    s = idx[k]; x0 = X[k]; l0 = Lg[k]
    dX = X[k+1:k+17] - x0; dL = Lg[k+1:k+17] - l0
    J = np.linalg.solve(dX, dL)  # 16x19, dL = dX @ J
    Js[s] = (x0.tolist(), l0.tolist(), J.tolist())
    for tr in trs:
        A = []; b = []
        for c in range(19):
            if c == s: continue
            g = J[:, s] - J[:, c]
            A.append(np.concatenate([-g, [1.0]])); b.append(l0[s] - l0[c])
        cvec = np.zeros(17); cvec[-1] = -1
        bnds = [(max(-3, x0[i] - tr) - x0[i], min(3, x0[i] + tr) - x0[i]) for i in range(16)] + [(None, None)]
        r = linprog(cvec, A_ub=np.array(A), b_ub=np.array(b), bounds=bnds)
        print(s, 'tr', tr, 'pred margin', round(r.x[-1], 2))
        V.append((x0 + r.x[:16]).tolist()); I.append(s)
json.dump(V, open('cand.json', 'w')); json.dump(I, open('cand_idx.json', 'w'))
json.dump(Js, open('localJ.json', 'w'))
