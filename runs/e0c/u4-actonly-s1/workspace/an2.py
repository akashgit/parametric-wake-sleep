import json, numpy as np
D = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c-u4-actonly-s1/'
H = np.load(D + 'H.npy'); L = np.load(D + 'L.npy')
M = np.array(json.load(open(D + 'meta.json'))); a, b, op = M.T
S = a + b
# 1) Is each hidden unit (op0) an additive function f(a)+g(b) passed through ReLU, and how sum-like?
# Check how much logits depend only on the sum: within-sum std of logits, per op
for o in (0, 1):
    m = op == o
    sd = [L[m & (S == s)].std(0).mean() for s in range(19) if (m & (S == s)).sum() > 1]
    print('op', o, 'mean within-sum logit std', np.mean(sd))
# op1 vs op0 logits at same sum (mean per sum)
diff = []
for s in range(19):
    m0, m1 = (op == 0) & (S == s), (op == 1) & (S == s)
    if m0.any() and m1.any(): diff.append(np.abs(L[m0].mean(0) - L[m1].mean(0)).max())
print('max |mean L_op1 - mean L_op0| at same sum:', max(diff))
print('global op1 max pairwise logit gap per sample:', (L[op == 1].max(1) - L[op == 1].min(1)).max())
print('global op0 max pairwise logit gap per sample:', (L[op == 0].max(1) - L[op == 0].min(1)).max())
# predicted required s using op0 samples as proxies for unseen op1 pairs
need = []
c = np.arange(19)
for i in np.where(op == 0)[0]:
    t = a[i] - b[i] + 9; d = L[i] - L[i, t]; k = (c - t) ** 2; mk = k > 0
    need.append((d[mk] / k[mk]).max())
print('proxy required s (unseen op1 pairs, using op0 logits):', max(need))
# 2) sum-units: active-region linear fit in S
Hz, Sz, az, bz = H[op == 0], S[op == 0], a[op == 0], b[op == 0]
for j in range(64):
    act = Hz[:, j] > 1e-3
    if act.sum() < 5: continue
    # fit h = alpha*a + beta*b + gamma on active samples
    X = np.c_[az[act], bz[act], np.ones(act.sum())]
    coef, res, *_ = np.linalg.lstsq(X, Hz[act, j], rcond=None)
    r = Hz[act, j] - X @ coef
    if abs(np.corrcoef(Hz[:, j], Sz)[0, 1]) > 0.85:
        on = Sz[act]; off = Sz[~act]
        print(f'unit {j}: h~{coef[0]:+.3f}a {coef[1]:+.3f}b {coef[2]:+.3f} (resid {np.abs(r).max():.3f}); on sums {on.min()}..{on.max()}, off sums {off.min() if len(off) else "-"}..{off.max() if len(off) else "-"}')
# 3) logits as function of sum: which class wins, shape
for s in [0, 4, 9, 14, 18]:
    m = (op == 0) & (S == s)
    if m.any(): print('sum', s, np.round(L[m].mean(0), 1))
