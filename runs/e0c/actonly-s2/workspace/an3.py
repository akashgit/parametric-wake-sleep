# For each unit j find a base input x0 where unit j is active and few others are,
# then a direction v that leaves every other active unit's pre-activation unchanged
# and keeps inactive units inactive. Then logits(x0+v)-logits(x0) = dh_j * W1[j].
import numpy as np, json
from scipy.optimize import linprog
d = np.load('w0.npz'); W0, b0 = d['W0'][:20], d['b0']
plans = {}
for j in range(64):
    others = [k for k in range(64) if k != j]
    # vars x(20), s(63) >=0 ; minimize sum s ; s_k >= pre_k + 0.3 (want pre_k<=-0.3), pre_j >= 1
    nA = 20 + 63
    A = []; ub = []
    for i, k in enumerate(others):
        row = np.zeros(nA); row[:20] = W0[:, k]; row[20 + i] = -1; A.append(row); ub.append(-b0[k] - 0.3)
    row = np.zeros(nA); row[:20] = -W0[:, j]; A.append(row); ub.append(b0[j] - 1.0)
    res = linprog(np.r_[np.zeros(20), np.ones(63)], A_ub=np.array(A), b_ub=ub, bounds=[(-20, 20)] * 20 + [(0, None)] * 63)
    x0 = res.x[:20]; pre = x0 @ W0 + b0
    act = [k for k in others if pre[k] > -1e-9]
    if len(act) >= 20: print(j, 'too many active', len(act)); continue
    # null space of active others
    if act:
        U, S, Vt = np.linalg.svd(W0[:, act].T)
        N = Vt[len(act):]
    else:
        N = np.eye(20)
    # pick v in null space maximizing |v.w_j|
    g = N @ W0[:, j]; v = N.T @ g; v /= (v @ W0[:, j])  # now v.w_j = 1
    # step size: increase pre_j by delta, keep inactive units inactive
    inact = [k for k in others if k not in act]
    slope = v @ W0[:, inact]; room = -pre[inact]
    lim = min([room[i] / slope[i] for i in range(len(inact)) if slope[i] > 1e-12] + [50.0])
    delta = 0.9 * lim
    plans[j] = dict(x0=x0.tolist(), x1=(x0 + delta * v).tolist(), dh=delta, nact=len(act), pre_j=pre[j])
    print(j, 'nact', len(act), 'delta %.2f' % delta)
json.dump(plans, open('plans.json', 'w'))
print(len(plans))
