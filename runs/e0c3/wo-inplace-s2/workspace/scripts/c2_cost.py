import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
Wh = sd['head.weight']; wf = sd['lnf.weight']
A = (Wh * wf); A = A - A.mean(1, keepdims=True)
Ad = A[:10] - A[:10].mean(0)
for c in range(10):
    t = -np.ones(10) / 9; t[c] = 1
    v = np.linalg.pinv(Ad) @ t
    lg = np.sqrt(128) * Ad @ v / np.linalg.norm(v)
    print('one-hot', c, 'gap', round(lg[c] - np.max(np.delete(lg, c)), 3))
# cost of removing MLP1 units: logit-effect * activation upper bound
fc = sd['blocks.1.fc.weight']; fb = sd['blocks.1.fc.bias']; out = sd['blocks.1.out.weight']
w2, b2 = L(1, 'ln2')
a = fc * w2; ac = a - a.mean(1, keepdims=True)
ub = np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc @ b2 + fb
ell = np.linalg.norm(Ad @ (out - out.mean(0)), axis=0)
cost = ell * np.maximum(ub, 0)
o = np.argsort(cost)
print('cost quantiles', np.quantile(cost, [0, .05, .1, .25, .5, 1]))
print('cumulative cost of cheapest k units', [(k, round(cost[o[:k]].sum(), 2)) for k in (11, 20, 30, 40, 50, 60, 80)])
print('total cost', cost.sum())
