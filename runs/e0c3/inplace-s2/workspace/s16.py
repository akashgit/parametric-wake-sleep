import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
E, P = m.tok.weight, m.pos.weight
Wq, Wk = B0.qkv.weight[:128], B0.qkv.weight[128:256]
bq, bk = B0.qkv.bias[:128], B0.qkv.bias[128:256]
g, be = B0.ln1.weight, B0.ln1.bias
ln = B0.ln1
C = torch.eye(128) - 1.0 / 128
def funcs(h, positions):
    sl = slice(h * 32, (h + 1) * 32)
    F, c = [], []
    for p in positions:
        toks = [12] if p == 7 else list(range(10))
        for t in toks:
            q = Wq @ ln(E[t] + P[p]) + bq
            F.append(q[sl] @ Wk[sl] / 32 ** 0.5); c.append(q[sl] @ bk[sl] / 32 ** 0.5)
    return torch.stack(F), torch.stack(c)
res = {}
for h in range(4):
    Fb, cb = funcs(h, [4, 5, 6])
    Fa, ca = funcs(h, [7, 8, 9, 10])
    for lam in [0.0, 0.5, 1.0]:
        d = Fb.mean(0) - lam * Fa.mean(0)
        z = C @ (g * d); z = z / z.std(unbiased=False)
        y = g * z + be
        sb, sa = Fb @ y + cb, Fa @ y + ca
        print('head', h, 'lam', lam, 'b-pos score min', round(sb.min().item(), 2), 'ans-pos score max', round(sa.max().item(), 2))
        res[(h, lam)] = z
torch.save(res, 'zcands.pt')
