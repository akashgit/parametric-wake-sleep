import torch, numpy as np, model, copy
m = model.load('B.pt')
rng = np.random.default_rng(1)
N = 2000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
# mean output per head via hooking: compute head outputs with teacher forcing and replace with mean (per position)
def run(m, s, ablate):  # ablate: (layer, head)
    x = m.tok(s) + m.pos(torch.arange(s.shape[1]))
    for li, B in enumerate(m.blocks):
        Bn, L, D = x.shape
        q, k, v = B.qkv(B.ln1(x)).split(D, 2)
        q, k, v = (t.view(Bn, L, 4, 32).transpose(1, 2) for t in (q, k, v))
        att = (q @ k.transpose(-1, -2)) / 32 ** 0.5
        att = att.masked_fill(torch.triu(torch.ones(L, L, dtype=torch.bool), 1), float('-inf')).softmax(-1)
        y = att @ v  # Bn,4,L,32
        for (l, h) in ablate:
            if l == li: y[:, h] = y[:, h].mean(0, keepdim=True)
        y = y.transpose(1, 2).reshape(Bn, L, D)
        x = x + B.proj(y)
        x = x + B.out(torch.relu(B.fc(B.ln2(x))))
    return m.head(m.lnf(x))
with torch.no_grad():
    for abl in [[]] + [[(l, h)] for l in range(2) for h in range(4)]:
        lg = run(m, s, abl)
        pred = lg[:, 7:11].argmax(-1)
        acc = (pred == s[:, 8:12]).float().mean(0).numpy()
        print(abl, acc.round(3), (pred == s[:, 8:12]).all(1).float().mean().item())
