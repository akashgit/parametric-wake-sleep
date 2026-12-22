import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0, B1 = m.blocks
rng = np.random.default_rng(1)
N = 8000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
s = model.make(a, b, 11); s[:, 3] = 10  # internally identical to '+' but with sub answer tokens fed
x = m.tok(s) + m.pos(torch.arange(12))
x1 = B0(x)  # after layer 0
a1, att = B1.attn(x1, True)
xm = x1 + a1  # before layer-1 MLP
ad = np.stack([(a // 10 ** i) % 10 for i in range(3)], 1)
bd = np.stack([(b // 10 ** i) % 10 for i in range(3)], 1)
cd = s[:, 8:12].numpy()
def probe(X, y, ntr=6000):
    X = np.concatenate([X, np.ones((len(X), 1))], 1)
    w = np.linalg.lstsq(X[:ntr], y[:ntr], rcond=None)[0]
    e = X[ntr:] @ w - y[ntr:]
    return np.abs(e).max(), np.sqrt((e ** 2).mean())
for name, R in [('L1 in (after L0)', x1), ('before L1 MLP', xm)]:
    for i in range(3):
        p = 7 + i
        X = B1.ln2(R[:, p]).numpy() if name != 'L1 in (after L0)' else B1.ln1(R[:, p]).numpy()
        feats = {'a_i': ad[:, i], 'b_i': bd[:, i], 's_i': ad[:, i] + bd[:, i], 'a-b_i': ad[:, i] - bd[:, i]}
        if i > 0:
            feats.update({'a_i-1': ad[:, i - 1], 'b_i-1': bd[:, i - 1], 's_i-1': ad[:, i - 1] + bd[:, i - 1], 'c_i-1': cd[:, i - 1],
                          'u': cd[:, i - 1] - ad[:, i - 1] + bd[:, i - 1]})
        print(name, 'pos', p, {k: tuple(np.round(probe(X, v.astype(float)), 3)) for k, v in feats.items()})
