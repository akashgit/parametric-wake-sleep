import torch, numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=220)
PATH = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s2/B.pt'
sd = {k: v.double().numpy() for k, v in torch.load(PATH).items()}
tok = sd['tok.weight']; pos = sd['pos.weight']

def ln(x, w, b, eps=1e-5):
    m = x.mean(-1, keepdims=True); v = ((x - m) ** 2).mean(-1, keepdims=True)
    return (x - m) / np.sqrt(v + eps) * w + b

def qkv(i):
    W = sd['blocks.%d.qkv.weight' % i]; b = sd['blocks.%d.qkv.bias' % i]
    return W[:128], b[:128], W[128:256], b[128:256], W[256:], b[256:]

def L(i, n):
    return sd['blocks.%d.%s.weight' % (i, n)], sd['blocks.%d.%s.bias' % (i, n)]

# normalized embedding table entries (function of a single (token, position) pair = embedding table analysis)
def nemb(t, p):
    w, b = L(0, 'ln1'); return ln(tok[t] + pos[p], w, b)

def toks_at(p):
    return [12] if p == 7 else ([10] if p == 3 else list(range(10)))
