from common import *
import build0, build1, build2, copy
m = model.load('B.pt')
info = build0.stage0(m, verbose=False)
info1 = build1.stage1(m, info, verbose=False)
info2 = build2.stage2(m, info, info1, verbose=False)
free = info2['free'].tolist()
print('add', model.accuracy(m, 10, n=3000), 'sub', model.accuracy(m, 11, n=3000))
sa, a, b = data(3000, 5, 10)
R = run(m, sa)
h = R['h1'][:, 7:11]
for name, idx in [('comp', free[0:4]), ('lookup', free[4:204]), ('c3', free[204:205]), ('rest-free', free[205:])]:
    act = h[:, :, idx]
    print(name, 'max act per pos', act.amax((0, 2)).numpy().round(3), 'frac any>0', (act > 0).any(-1).float().mean(0).numpy().round(3))
m2 = copy.deepcopy(m)
m2.blocks[1].out.weight[:, free[4:]] = 0
print('add with lookup+c3 zeroed', model.accuracy(m2, 10, n=3000))
m3 = copy.deepcopy(m2); m3.blocks[1].out.weight[:, free[:4]] = 0
print('add with comp also zeroed', model.accuracy(m3, 10, n=3000))
