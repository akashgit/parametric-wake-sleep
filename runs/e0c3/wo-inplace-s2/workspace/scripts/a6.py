import sys; sys.path.insert(0, '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/scripts')
from common import *
head = sd['head.weight']; wf = sd['lnf.weight']
U = head[:10] * wf  # digit readout on centred residual (before /sigma)
U = U - U.mean(0)  # only relative digit logits matter
U = U - U.mean(1, keepdims=True) * 0
for i in range(2):
    fc = sd['blocks.%d.fc.weight' % i]; fb = sd['blocks.%d.fc.bias' % i]; out = sd['blocks.%d.out.weight' % i]
    w2, b2 = L(i, 'ln2')
    a = fc * w2; ac = a - a.mean(1, keepdims=True)
    ub = np.linalg.norm(ac, axis=1) * np.sqrt(128) + fc @ b2 + fb
    oc = out - out.mean(0)
    ell = U @ oc  # 10 x 512
    en = np.linalg.norm(ell, axis=0)
    print('block', i, 'logit-effect norm quantiles', np.quantile(en, [0, .02, .05, .1, .25, .5, .75, 1]))
    print(' ub quantiles', np.quantile(ub, [0, .25, .5, 1]))
    o = np.argsort(en)
    print(' smallest', [(int(j), round(en[j], 3), round(ub[j], 2)) for j in o[:40]])
# head readout of block-1 attention heads
for i in range(2):
    P = sd['blocks.%d.proj.weight' % i]
    for h in range(4):
        Ph = P[:, 32 * h:32 * h + 32]
        print('block', i, 'head', h, 'proj col-block norm', np.linalg.norm(Ph), 'logit-effect', np.linalg.norm(U @ (Ph - Ph.mean(0))))
