import torch, numpy as np, model
np.set_printoptions(precision=3, suppress=True, linewidth=200)
torch.set_grad_enabled(False)
m = model.load('B.pt')
B0 = m.blocks[0]
cands = torch.load('zcands.pt'); cands['zminus'] = torch.load('zminus.pt')
s3 = (m.tok.weight[10] + m.pos.weight[3]).std(unbiased=False)
rng = np.random.default_rng(3)
N = 6000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
a, b = np.maximum(a, b), np.minimum(a, b)
ss = model.make(a, b, 11); sa = ss.clone(); sa[:, 3] = 10
def mlp0_in(s):
    x = m.tok(s) + m.pos(torch.arange(12))
    a_, att = B0.attn(x, True)
    return B0.ln2(x + a_), att
for key, z in cands.items():
    m.tok.weight[11] = z * s3 - m.pos.weight[3]
    Xs, att = mlp0_in(ss); Xa, _ = mlp0_in(sa)
    out = []
    for p in [4, 5, 6]:
        S, A = Xs[:, p].numpy(), Xa[:, p].numpy()
        tr = slice(0, 4000); te = slice(4000, None)
        mu = S[tr].mean(0) - A[tr].mean(0)
        Sig = np.cov(np.concatenate([S[tr] - S[tr].mean(0), A[tr] - A[tr].mean(0)]).T) + 1e-3 * np.eye(128)
        w = np.linalg.solve(Sig, mu)
        ps, pa = S[te] @ w, A[te] @ w
        out.append(((ps.min() - pa.max()) / np.concatenate([ps, pa]).std()).round(2))
    dans = (Xs[:, 7:11] - Xa[:, 7:11]).norm(dim=-1).mean(0).numpy()
    print(key, 'b-pos gap', out, ' ans-pos mean change', dans.round(3), ' max att to 3 at b', att[:, :, 4:7, 3].mean(0).max(0).values.numpy().round(2))
