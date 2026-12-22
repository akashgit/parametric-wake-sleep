import torch, numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=220)
ROOT = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c3-wo-widen-s2/'
sd = {k: v.double().numpy() for k, v in torch.load(ROOT + 'B.pt').items()}
T = sd['tok.weight']; P = sd['pos.weight']
D = 128; H = 4; DH = 32

def ln(x, w, b, eps=1e-5):
    mu = x.mean(-1, keepdims=True)
    var = ((x - mu) ** 2).mean(-1, keepdims=True)
    return (x - mu) / np.sqrt(var + eps) * w + b

def qkv(i):
    W = sd[f'blocks.{i}.qkv.weight']; b = sd[f'blocks.{i}.qkv.bias']
    return W[:D], b[:D], W[D:2*D], b[D:2*D], W[2*D:], b[2*D:]

# embedding-level vectors: E[t,p] = tok[t] + pos[p]
E = T[:, None, :] + P[None, :, :]
L0 = ln(E, sd['blocks.0.ln1.weight'], sd['blocks.0.ln1.bias'])  # (13,12,128)
