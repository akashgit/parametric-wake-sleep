from common import *
import build0, build1, copy
orig = model.load('B.pt')
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=False)
print('full', model.accuracy(m, 10, n=4000))
def restore(mm, head):
    sl = slice(head * 32, (head + 1) * 32)
    for k in range(3):
        mm.blocks[1].qkv.weight[k * 128:(k + 1) * 128][sl] = orig.blocks[1].qkv.weight[k * 128:(k + 1) * 128][sl]
        mm.blocks[1].qkv.bias[k * 128:(k + 1) * 128][sl] = orig.blocks[1].qkv.bias[k * 128:(k + 1) * 128][sl]
    mm.blocks[1].proj.weight[:, sl] = orig.blocks[1].proj.weight[:, sl]
m2 = copy.deepcopy(m); restore(m2, 3); print('HS restored', model.accuracy(m2, 10, n=4000))
m3 = copy.deepcopy(m); restore(m3, 1); m3.blocks[1].proj.bias[:] = orig.blocks[1].proj.bias; print('H1 restored', model.accuracy(m3, 10, n=4000))
# errors breakdown for full
s, a, b = data(4000, 123, 10)
pred = model.answer(m, s)
bad = ~(pred == s[:, 8:]).all(1)
print('bad positions', (pred != s[:, 8:])[bad].float().sum(0))
for k in bad.nonzero()[:5, 0]:
    print(a[k], b[k], pred[k].tolist(), s[k, 8:].tolist())
