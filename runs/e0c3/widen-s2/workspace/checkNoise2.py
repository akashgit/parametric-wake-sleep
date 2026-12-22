import torch, model
from common import *
sd = torch.load('stageC.pt'); g = build_model(sd)
P = torch.load('P.pt')
tokW, posW = sd['tok.weight'], sd['pos.weight']
VT = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12]
rows = [tokW[t] for t in VT] + [posW[j] for j in range(12)] + [torch.ones(128)]
tg = [float(t) if t < 10 else 0. for t in VT] + [0.] * 12 + [0.]


def attn_out(seed, n):
    s = data(model.MINUS, n, seed)
    with torch.no_grad():
        x = g.tok(s[:, :11]) + g.pos(torch.arange(11))
        return s, x + g.blocks[0].attn(x), g.blocks[0].attn(x)


s, xm, A = attn_out(5, 3000)
A = A[:, 3:11] - (A[:, 3:11] @ P.T) @ P            # old-space part at positions 3..10
means = [A[:, j].mean(0) for j in range(8)]
Ac = torch.cat([A[:, j] - means[j] for j in range(8)])
ev, V = torch.linalg.eigh(Ac.T @ Ac / len(Ac))
s2, xm2, _ = attn_out(9, 3000)                         # held-out check
idx = s2[:, :11]
for k in (0, 10, 20, 30, 40, 50, 60):
    pcs = list(V[:, -k:].T) if k else []
    try:
        r = solve_functional(rows, tg, list(P) + means + pcs)
    except AssertionError as e:
        print(k, 'infeasible'); continue
    val = xm2 @ r
    err = (val - idx.double() * (idx < 10))[:, 3:]
    print(k, 'held-out own-token readout max err %.3f  std %.3f  |r| %.2f' % (err.abs().max(), err.std(), r.norm()))
