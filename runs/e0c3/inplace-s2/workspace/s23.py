from common import *
import build0, build1
np.set_printoptions(precision=2, suppress=True, linewidth=200)
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=True)
B1 = m.blocks[1]
s = model.make(np.array([951, 730, 989, 555]), np.array([564, 43, 329, 123]), 11)
R = run(m, s)
y = B1.ln1(R['x1'])
q, k, v = B1.qkv(y).split(128, 2)
q1, k1 = q[..., 32:64] / 32 ** 0.5, k[..., 32:64]
for n in range(len(s)):
    print('ex', n, s[n].tolist())
    for p in [8, 9]:
        print('  query', p, q1[n, p, :6].numpy())
    for j in [0, 1, 2, 3, 4, 5, 6]:
        print('  key pos', j, k1[n, j, :6].numpy())
