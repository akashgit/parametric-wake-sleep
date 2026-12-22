from common import *
import build0, build1, build2, copy
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=False)
info2 = build2.stage2(m, info, info1, verbose=False)
free = info2['free'].tolist()
def digerr(mm, op=10):
    s, a, b = data(6000, 777, op)
    R = run(mm, s); pred = R['logits'][:, 7:11].argmax(-1)
    bad = pred != s[:, 8:12]
    return bad.float().mean(0).numpy().round(4), round(bad.any(1).float().mean().item(), 4)
print('final add', digerr(m), 'sub', digerr(m, 11))
for name, idx in [('comp', free[0:4]), ('lookup', free[4:204]), ('c3', free[204:205])]:
    mm = copy.deepcopy(m); mm.blocks[1].out.weight[:, idx] = 0
    print('zero', name, 'add', digerr(mm))
# add-time activations of lookup/c3 units
s, a, b = data(3000, 5, 10); R = run(m, s)
h = R['h1'][:, 7:11]
print('lookup max act on add per pos', h[:, :, free[4:205]].amax((0, 2)).numpy().round(3))
# HS output under add: original vs now
m0 = model.load('B.pt'); R0 = run(m0, s)
