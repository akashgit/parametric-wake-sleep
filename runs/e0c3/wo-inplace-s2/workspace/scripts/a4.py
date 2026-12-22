import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
for i in range(2):
    fc = sd['blocks.%d.fc.weight' % i]; fb = sd['blocks.%d.fc.bias' % i]
    out = sd['blocks.%d.out.weight' % i]
    w2, b2 = L(i, 'ln2')
    # LN2 output = w2*z + b2 with z mean 0, |z| = sqrt(128). max of a.z over such z: |a - mean(a)| * sqrt(128)
    a = fc * w2
    ac = a - a.mean(1, keepdims=True)
    ub = np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc @ b2 + fb
    lb = -np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc @ b2 + fb
    on = np.linalg.norm(out, axis=0)
    print('block', i, 'provably dead units:', np.sum(ub < 0), 'always-on:', np.sum(lb > 0))
    print(' fc row norm quantiles', np.quantile(np.linalg.norm(fc, axis=1), [0, .05, .25, .5, .75, 1]))
    print(' out col norm quantiles', np.quantile(on, [0, .05, .25, .5, .75, 1]))
    print(' bias quantiles', np.quantile(fb, [0, .05, .25, .5, .75, 1]))
    print(' smallest out col norms', np.sort(on)[:20])
    print(' smallest (fc row norm * out col norm)', np.sort(on * np.linalg.norm(fc, axis=1))[:30])
