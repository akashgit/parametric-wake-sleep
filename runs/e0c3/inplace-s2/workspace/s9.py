import torch, numpy as np, model
np.set_printoptions(precision=4, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0, B1 = m.blocks
rng = np.random.default_rng(1)
N = 12000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
s = model.make(a, b, 11); s[:, 3] = 10
x = m.tok(s) + m.pos(torch.arange(12))
x1 = B0(x)
Y = B1.ln1(x1).numpy()
ntr = 8000
def probe(X, y):
    X = np.concatenate([X, np.ones((len(X), 1))], 1)
    w = np.linalg.lstsq(X[:ntr], y[:ntr], rcond=None)[0]
    e = X[ntr:] @ w - y[ntr:]
    return np.abs(e).max().round(3), np.sqrt((e ** 2).mean()).round(4)
for j in [0, 1, 2, 4, 5, 6]:
    print(j, 'digit value probe', probe(Y[:, j], s[:, j].numpy().astype(float)))
# joint: one functional giving +d at a-positions (0,1,2) and -d at b positions (4,5,6)
X = np.concatenate([Y[:, j] for j in [0, 1, 2, 4, 5, 6]])
idx = np.concatenate([np.arange(N) for j in range(6)])
y = np.concatenate([s[:, j].numpy() * (1 if j < 3 else -1) for j in [0, 1, 2, 4, 5, 6]]).astype(float)
perm = np.argsort(idx < ntr)[::-1]
Xa = np.concatenate([X, np.ones((len(X), 1))], 1)
tr = idx < ntr
w = np.linalg.lstsq(Xa[tr], y[tr], rcond=None)[0]
e = Xa[~tr] @ w - y[~tr]
print('joint signed digit', np.abs(e).max(), np.sqrt((e ** 2).mean()))
# position code: functional = 1 on positions {2,6}, 0 on {0,1,4,5}
y = np.concatenate([np.full(N, 1.0 if j in (2, 6) else 0.0) for j in [0, 1, 2, 4, 5, 6]])
w = np.linalg.lstsq(Xa[tr], y[tr], rcond=None)[0]
e = Xa[~tr] @ w - y[~tr]
print('pos code', np.abs(e).max(), np.sqrt((e ** 2).mean()), 'w norm', np.linalg.norm(w))
