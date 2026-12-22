from common import *
import build0, build1
np.set_printoptions(precision=2, suppress=True, linewidth=220)
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
build1.stage1(m, info, verbose=False)
B1 = m.blocks[1]
ss, a, b = data(4000, 61, 11)
R = run(m, ss)
att1 = R['att1'][:, 1]
y = B1.ln1(R['x1'])
q, k, _ = B1.qkv(y).split(128, 2)
q1, k1 = q[..., 32:64], k[..., 32:64]
for i, p in [(1, 8), (2, 9)]:
    br = ((a % 10 ** i) < (b % 10 ** i)).astype(float)
    wb = att1[:, p, 4:7].sum(-1).numpy()
    for n in np.nonzero(np.abs(wb - br) > 0.3)[0]:
        print('p', p, 'a=%03d b=%03d' % (a[n], b[n]), 'c_prev', ss[n, p].item(), 'br', br[n], 'wb %.2f' % wb[n])
        sc = (k1[n, :p + 1] @ q1[n, p]) / 32 ** 0.5
        print('   scores', sc.numpy())
        print('   q', (q1[n, p, :14] / 32 ** 0.5).numpy())
        for j in [1, 2, 5, 6]: print('   k', j, k1[n, j, :14].numpy())
