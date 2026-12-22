import torch, numpy as np, model
torch.set_grad_enabled(False)

def data(n, seed, op):
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 1000, n); b = rng.integers(0, 1000, n)
    if op == model.MINUS: a, b = np.maximum(a, b), np.minimum(a, b)
    return model.make(a, b, op), a, b

def lda_dir(P, Nn, reg=1e-3):
    """Fisher direction separating rows P (positive) from Nn (negative). Returns w, threshold midpoint, margin info."""
    mu = P.mean(0) - Nn.mean(0)
    R = np.concatenate([P - P.mean(0), Nn - Nn.mean(0)])
    Sig = R.T @ R / len(R) + reg * np.eye(P.shape[1])
    w = np.linalg.solve(Sig, mu)
    pp, pn = P @ w, Nn @ w
    return w, pp.min(), pn.max()

def run(m, s):
    """Return dict of intermediate activations."""
    B0, B1 = m.blocks
    x0 = m.tok(s) + m.pos(torch.arange(s.shape[1]))
    a0, att0 = B0.attn(x0, True); xa = x0 + a0
    h0 = torch.relu(B0.fc(B0.ln2(xa))); x1 = xa + B0.out(h0)
    a1, att1 = B1.attn(x1, True); xb = x1 + a1
    h1 = torch.relu(B1.fc(B1.ln2(xb))); x2 = xb + B1.out(h1)
    return dict(x0=x0, xa=xa, h0=h0, x1=x1, xb=xb, h1=h1, x2=x2, att0=att0, att1=att1, logits=m.head(m.lnf(x2)))
