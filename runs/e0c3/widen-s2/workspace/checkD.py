import torch, model
from common import *
sd = torch.load('stageD.pt'); g = build_model(sd)
P = torch.load('P.pt')
names = ['m', 'phi', 'l01', 'l02', 'l11', 'l12', 'l21', 'l22', 'cA0', 'cA1', 'cA2', 'tok',
         'n3', 'n4', 'n5', 'n6', 'n7', 'n8', 'n9', 'n10', 'pa0', 'pa1', 'pa2', 'pb', 'pb2']
C = {n: i for i, n in enumerate(names)}
s = data(model.MINUS, 3000, 11)
cache = []
with torch.no_grad(): g(s[:, :11], cache=cache)
x1 = cache[1]['resid'] @ P.T
for h in range(3):
    e = x1[:, 3, C[f'cA{h}']] - s[:, h]
    print(f'cA{h} at pos3 - digit: min {e.min():.4f} max {e.max():.4f}')
tk = s[:, :11].double() * (s[:, :11] < 10)
e = x1[:, 3:11, C['tok']] - tk[:, 3:11]
print('tok channel err pos3..10: min %.4f max %.4f' % (e.min(), e.max()))
for p in range(3, 11):
    v = x1[:, 3:11, C[f'n{p}']]
    print(f'n{p}: at p min {v[:, p - 3].min():.4f} max {v[:, p - 3].max():.4f}; elsewhere maxabs {torch.cat([v[:, :p - 3], v[:, p - 2:]], 1).abs().max():.2e}')
# plus: all gated channels zero
sp = data(model.PLUS, 500, 3)
cache = []
with torch.no_grad(): g(sp[:, :11], cache=cache)
xp = cache[1]['resid'] @ P.T
print('plus: max |gated channels|', xp[..., 8:20].abs().max().item(), ' lanes max', xp[..., 2:8].abs().max().item())
