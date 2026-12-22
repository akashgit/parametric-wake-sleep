import torch, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=220)
_raw = torch.load('/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-inplace-s1/B.pt')
sd = dict((k, v.double().numpy()) for k, v in _raw.items())
T = sd['tok.weight']; P = sd['pos.weight']

def ln(x, w, b, eps=1e-5):
    x = x - x.mean(-1, keepdims=True)
    return x / np.sqrt((x**2).mean(-1, keepdims=True) + eps) * w + b

def qkv(i):
    W = sd[f'blocks.{i}.qkv.weight']; B = sd[f'blocks.{i}.qkv.bias']
    return W[:128], W[128:256], W[256:], B[:128], B[128:256], B[256:]
