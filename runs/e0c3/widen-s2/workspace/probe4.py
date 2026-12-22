import torch, numpy as np, model
torch.set_printoptions(precision=4, sci_mode=True, linewidth=200)
m = model.load('B.pt')
sd = m.state_dict()
print('tok norms', sd['tok.weight'].norm(dim=1))
print('pos norms', sd['pos.weight'].norm(dim=1))
rng = np.random.default_rng(1)
N = 4000
a = rng.integers(0, 1000, N); b = rng.integers(0, 1000, N)
s = model.make(a, b, 10)
cache = []
with torch.no_grad(): m(s[:, :11], cache=cache)
for L in (0, 1, 2):
    R = cache[L]['resid'][:, :11].reshape(-1, 128)
    C = R.T @ R / len(R)  # second moment (not centered)
    ev = torch.linalg.eigvalsh(C)
    print('layer', L, 'second-moment eigs smallest 40:', ev[:40])
for n, W in [('fc0', sd['blocks.0.fc.weight']), ('out0', sd['blocks.0.out.weight']), ('proj0', sd['blocks.0.proj.weight']), ('qkv1', sd['blocks.1.qkv.weight']), ('proj1', sd['blocks.1.proj.weight']), ('out1', sd['blocks.1.out.weight']), ('head', sd['head.weight'])]:
    print(n, 'sing', torch.linalg.svdvals(W)[-20:])
print('gammas', sd['blocks.0.ln1.weight'].abs().min(), sd['blocks.1.ln1.weight'].abs().min(), sd['blocks.1.ln2.weight'].abs().min(), sd['lnf.weight'].abs().min())
