import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
E, P = m.tok.weight, m.pos.weight
Wq, Wk = B0.qkv.weight[:128], B0.qkv.weight[128:256]
bq, bk = B0.qkv.bias[:128], B0.qkv.bias[128:256]
g, be = B0.ln1.weight, B0.ln1.bias
def ln(x): return B0.ln1(x)
# all queries at answer positions: pos 7 token '=', pos 8..10 tokens 0..9
Q = []  # (pos, tok, q[128])
for p in range(7, 11):
    toks = [12] if p == 7 else list(range(10))
    for t in toks:
        Q.append((p, t, Wq @ ln(E[t] + P[p]) + bq))
# competitor keys max score per query/head: keys at positions 0..p with any token (digits at operand, '+', '=', digits)
def keyset(p):
    ks = []
    for j in range(p + 1):
        toks = list(range(10)) if j not in (3, 7) else ([10] if j == 3 else [12])
        for t in toks: ks.append(Wk @ ln(E[t] + P[j]) + bk)
    return torch.stack(ks)
for h in range(4):
    sl = slice(h * 32, (h + 1) * 32)
    F = torch.stack([(q[sl] @ Wk[sl]) / 32 ** 0.5 for (_, _, q) in Q])  # functionals on y
    c = torch.stack([(q[sl] @ bk[sl]) / 32 ** 0.5 for (_, _, q) in Q])
    comp = torch.stack([(keyset(p)[:, sl] @ q[sl]).max() / 32 ** 0.5 for (p, _, q) in Q])
    # y = g*z + be, z zero-mean unit var. maximize min (F y + c - comp): least-norm u=g*z with F u = 1
    Fg = F * g[None]
    C = torch.eye(128) - 1.0 / 128
    A = Fg @ C
    z = C @ torch.linalg.pinv(A) @ torch.ones(len(Q))
    z = z / z.std(unbiased=False)
    y = g * z + be
    sc = F @ y + c
    z2 = C @ (g * F.mean(0)); z2 = z2 / z2.std(unbiased=False); y2 = g * z2 + be; sc2 = F @ y2 + c
    print('   meandir: min', sc2.min().item(), 'mean', sc2.mean().item(), 'per pos min', [sc2[[i for i, qq in enumerate(Q) if qq[0] == p]].min().item() for p in range(7, 11)])
    print('head', h, 'pos3 score min/mean', sc.min().item(), sc.mean().item(), ' competitor max', comp.max().item(), ' margin min', (sc - comp).min().item())
