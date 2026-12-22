import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
z = torch.load('zminus.pt')
s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
m.tok.weight[11] = z * s3 - m.pos.weight[3]
rng = np.random.default_rng(3)
N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
ss = model.make(a, b, 11)
a2 = rng.integers(0, 1000, N); b2 = rng.integers(0, 1000, N)
sa = model.make(a2, b2, 10)
def mlp0_in(s):
    x = m.tok(s) + m.pos(torch.arange(12))
    x = x + B0.attn(x)
    return B0.ln2(x)
Xs, Xa = mlp0_in(ss), mlp0_in(sa)
for p in range(4, 11):
    S, A = Xs[:, p].numpy(), Xa[:, p].numpy()
    tr = slice(0, 4000); te = slice(4000, None)
    mu = S[tr].mean(0) - A[tr].mean(0)
    Sig = np.cov(np.concatenate([S[tr] - S[tr].mean(0), A[tr] - A[tr].mean(0)]).T) + 1e-3 * np.eye(128)
    w = np.linalg.solve(Sig, mu)
    ps, pa = S[te] @ w, A[te] @ w
    print(p, 'sub min', ps.min().round(2), 'add max', pa.max().round(2), 'gap/std', ((ps.min() - pa.max()) / np.concatenate([ps, pa]).std()).round(2))
