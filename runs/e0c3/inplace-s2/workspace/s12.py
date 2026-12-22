import torch, numpy as np, model, itertools
np.set_printoptions(precision=2, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
E, P = m.tok.weight, m.pos.weight
Wq, Wk = B0.qkv.weight[:128], B0.qkv.weight[128:256]
bq, bk = B0.qkv.bias[:128], B0.qkv.bias[128:256]
g, be = B0.ln1.weight, B0.ln1.bias
ln = B0.ln1
C = torch.eye(128) - 1.0 / 128
def funcs(h, p):
    sl = slice(h * 32, (h + 1) * 32)
    toks = [12] if p == 7 else list(range(10))
    F, c = [], []
    for t in toks:
        q = Wq @ ln(E[t] + P[p]) + bq
        F.append(q[sl] @ Wk[sl] / 32 ** 0.5); c.append(q[sl] @ bk[sl] / 32 ** 0.5)
    return torch.stack(F), torch.stack(c)
best = None
for assign in itertools.product(range(4), repeat=4):  # head for pos 7,8,9,10
    Fs, cs = zip(*[funcs(h, p) for h, p in zip(assign, range(7, 11))])
    F = torch.cat(Fs); c = torch.cat(cs)
    A = (F * g[None]) @ C
    z = C @ torch.linalg.pinv(A) @ torch.ones(len(F))
    z = z / z.std(unbiased=False)
    sc = F @ (g * z + be) + c
    if best is None or sc.min() > best[0]: best = (sc.min().item(), assign, z)
print('best min score', best[0], 'assign', best[1])
torch.save(best[2], 'zminus.pt')
