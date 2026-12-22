from common import *
import build0, build1, build2
np.set_printoptions(precision=2, suppress=True, linewidth=200)
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=False)
info2 = build2.stage2(m, info, info1, verbose=False)
free = info2['free'].tolist()
lk = free[4:204]
ss, a, b = data(6, 5, 11)
R = run(m, ss)
for k in range(6):
    print('a=%d b=%d target' % (a[k], b[k]), ss[k, 8:].tolist(), 'pred(teacher forced)', R['logits'][k, 7:11].argmax(-1).tolist())
    for p in range(7, 11):
        h = R['h1'][k, p, lk]
        top = torch.topk(h, 3)
        xb = R['xb'][k, p]
        print('   pos', p, 'sigma %.2f' % xb.std(unbiased=False).item(), 'top units', [(lk.index(lk[i]) if False else i, round(v, 3)) for v, i in zip(top.values.tolist(), top.indices.tolist())],
              'logits', R['logits'][k, p, :10].numpy())
