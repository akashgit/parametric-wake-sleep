"""Shared helpers for constructing the subtraction edit (no training anywhere)."""
import torch, numpy as np, model
torch.set_default_dtype(torch.float64)
D = 128


def load_sd(path='B.pt'):
    return {k: v.double().clone() for k, v in torch.load(path, map_location='cpu').items()}


def build_model(sd):
    m = [sd[f'blocks.{i}.fc.weight'].shape[0] for i in range(2)]
    g = model.GPT(m=m).double()
    g.load_state_dict(sd)
    return g.eval()


def data(op, n=2000, seed=123):
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 1000, n); b = rng.integers(0, 1000, n)
    if op == model.MINUS: a, b = np.maximum(a, b), np.minimum(a, b)
    return model.make(a, b, op)


@torch.no_grad()
def acc(g, op, n=2000, seed=123):
    s = data(op, n, seed)
    x = s[:, :8].clone()
    for _ in range(4):
        nxt = g(x)[:, -1].argmax(-1, keepdim=True); x = torch.cat([x, nxt], 1)
    return float((x[:, 8:] == s[:, 8:]).all(1).double().mean())


@torch.no_grad()
def margins(g, op, n=2000, seed=123):
    """teacher-forced logit margin (correct - best other) per answer position"""
    s = data(op, n, seed)
    lg = g(s[:, :11])[:, 7:11]
    t = s[:, 8:12]
    c = lg.gather(-1, t[..., None])[..., 0]
    l2 = lg.clone(); l2.scatter_(-1, t[..., None], -1e9)
    return (c - l2.max(-1).values)


def ln_read(W, b, gamma, beta, r, out_vec):
    """Add to Linear(W,b) (which reads LN output y) a term out_vec * (r . x) / sigma,
    where r is a residual-space functional with r . 1 = 0.  Exact identity:
    (r/gamma) . y = r.(x - mean)/sigma + (r/gamma).beta."""
    w = r / gamma
    W += torch.outer(out_vec, w)
    b -= out_vec * (w @ beta)


def ln_blind(W, b, gamma, beta, e):
    """Make Linear(W,b) reading LN output blind to residual direction e (unit, e . 1 = 0)."""
    c = W @ (gamma * e)          # current response to the e-component
    ln_read(W, b, gamma, beta, e, -c)


def solve_functional(rows, targets, extra_orth=()):
    """min-norm r with rows @ r = targets and r orthogonal to extra_orth vectors."""
    A = torch.stack(list(rows) + list(extra_orth))
    t = torch.cat([torch.as_tensor(targets, dtype=torch.float64), torch.zeros(len(extra_orth))])
    r = torch.linalg.pinv(A) @ t
    err = (A @ r - t).abs().max()
    assert err < 1e-6, f'functional constraints not satisfiable: {err}'
    return r
