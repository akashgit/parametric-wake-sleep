import json, numpy as np, sys
# Design per-class vectors via LP on a local linear model of B: logits ~ f0 + J^T x
try:
    from scipy.optimize import linprog
except ImportError:
    linprog = None
L = np.array(json.load(open('r1_logits.json')))
f0 = L[0]; P = L[1:17]; M = L[17:33]
J = (P - M) / 4   # 16 x 19
bound = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
out = []
for s in range(19):
    # variables x(16), t ; maximize t
    A = []; b = []
    for c in range(19):
        if c == s: continue
        # t - (J_s-J_c).x <= f0_s - f0_c
        A.append(np.concatenate([-(J[:, s] - J[:, c]), [1.0]])); b.append(f0[s] - f0[c])
    cvec = np.zeros(17); cvec[-1] = -1
    r = linprog(cvec, A_ub=np.array(A), b_ub=np.array(b), bounds=[(-bound, bound)] * 16 + [(None, None)])
    x = r.x[:16]
    pred = f0 + J.T @ x
    srt = np.sort(pred)[::-1]
    print(s, 'pred argmax', pred.argmax(), 'pred margin', round(srt[0] - srt[1], 2))
    out.append(x.tolist())
json.dump(out, open('p2.json', 'w'))
