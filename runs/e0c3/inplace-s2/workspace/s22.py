from common import *
import build0, build1
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
print('after stage0 add', model.accuracy(m, 10, n=4000))
info1 = build1.stage1(m, info, verbose=False)
print('after stage1 add', model.accuracy(m, 10, n=4000))
ss, a, b = data(4000, 61, 11)
R = run(m, ss)
att1 = R['att1'][:, 1]
for i, p in [(1, 8), (2, 9)]:
    br = ((a % 10 ** i) < (b % 10 ** i)).astype(float)
    wb = att1[:, p, 4:7].sum(-1).numpy()
    bad = np.abs(wb - br) > 0.3
    print('pos', p, 'n bad', bad.sum(), 'of', len(a))
    for k in np.nonzero(bad)[0][:8]:
        print('   a=%03d b=%03d c_prev=%d br=%d wb=%.2f' % (a[k], b[k], ss[k, p].item(), br[k], wb[k]), 'attn', att1[k, p, :p + 1].numpy().round(2))
