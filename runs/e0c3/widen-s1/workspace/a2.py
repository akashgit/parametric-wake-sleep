# ablation study: mean-ablate components at answer positions, teacher forced per-digit accuracy
import torch, numpy as np, model as M
import torch.nn.functional as F
m = M.load('B.pt')
rng = np.random.default_rng(0)
N = 3000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = M.make(a, b, M.PLUS)
X = s[:, :11]; Y = s[:, 8:12]

def run(x_idx, abl=None, means=None, record=False):
    # abl: set of (layer, comp, pos) comp in 'h0'..'h3','mlp'
    x = m.tok(x_idx) + m.pos(torch.arange(x_idx.shape[1]))
    rec = {}
    for L, blk in enumerate(m.blocks):
        B_, T_, D = x.shape
        q, k, v = blk.qkv(blk.ln1(x)).split(D, 2)
        q, k, v = (t.view(B_, T_, 4, 32).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / 32 ** 0.5
        att = att.masked_fill(torch.triu(torch.ones(T_, T_, dtype=torch.bool), 1), float('-inf')).softmax(-1)
        y = (att @ v)  # B h T 32
        Wp = blk.proj.weight  # D x D
        outs = []
        for h in range(4):
            oh = y[:, h] @ Wp[:, h*32:(h+1)*32].T
            outs.append(oh)
        for h in range(4):
            key = (L, f'h{h}')
            rec[key] = outs[h]
            if abl:
                for (l2, c2, p2) in abl:
                    if l2 == L and c2 == f'h{h}':
                        outs[h] = outs[h].clone(); outs[h][:, p2] = means[key][p2]
        x = x + sum(outs) + blk.proj.bias
        mo = blk.out(F.relu(blk.fc(blk.ln2(x))))
        rec[(L, 'mlp')] = mo
        if abl:
            for (l2, c2, p2) in abl:
                if l2 == L and c2 == 'mlp':
                    mo = mo.clone(); mo[:, p2] = means[(L, 'mlp')][p2]
        x = x + mo
    return m.head(m.lnf(x)), rec

with torch.no_grad():
    lg, rec = run(X)
    means = {k: v.mean(0) for k, v in rec.items()}
    base = (lg[:, 7:11].argmax(-1) == Y).float().mean(0)
    print('base', base.numpy())
    for L in range(2):
        for c in ['h0', 'h1', 'h2', 'h3', 'mlp']:
            row = []
            for p in range(4, 11):
                lg2, _ = run(X, [(L, c, p)], means)
                acc = (lg2[:, 7:11].argmax(-1) == Y).float().mean(0).numpy()
                row.append(''.join(f'{v:.2f} ' for v in acc))
            print(L, c, ' | '.join(row))
