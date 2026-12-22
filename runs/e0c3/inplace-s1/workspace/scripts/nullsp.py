"""Rank of (embedding + layer-0 attention output) under '+' over many sequences: directions outside its span are exactly
empty before MLP0 writes."""
from common import *
m = loadB()
_, _, sp = data(20000, seed=3)
with torch.no_grad():
    x = m.tok(sp[:, :11]) + m.pos(torch.arange(11))
    y = x + m.blocks[0].attn(x)
Y = y.reshape(-1, 128).double()
s = torch.linalg.svdvals(Y)
np.set_printoptions(linewidth=200, precision=3)
print('singular values (smallest 12):', s[-12:].numpy(), ' largest', s[0].item())
print('all sv:', s.numpy())
# analytic: span of emb rows + per-head W_O W_V S + biases
sd = m.state_dict()
tok = sd['tok.weight'].double(); pos = sd['pos.weight'].double()
cols = [tok[:13].T, pos[:11].T]
g, b = sd['blocks.0.ln1.weight'].double(), sd['blocks.0.ln1.bias'].double()
Wv = sd['blocks.0.qkv.weight'].double()[256:]; bv = sd['blocks.0.qkv.bias'].double()[256:]
Wo = sd['blocks.0.proj.weight'].double(); bo = sd['blocks.0.proj.bias'].double()
Tc = tok - tok.mean(1, keepdim=True); Pc = pos - pos.mean(1, keepdim=True)
Sb = torch.cat([(Tc * g).T, (Pc * g).T, b[:, None]], 1)    # LN1 outputs lie in span of these (affine)
for h in range(4):
    cols.append(Wo[:, h * 32:(h + 1) * 32] @ (Wv[h * 32:(h + 1) * 32] @ Sb))
    cols.append((Wo[:, h * 32:(h + 1) * 32] @ bv[h * 32:(h + 1) * 32])[:, None])
cols.append(bo[:, None])
M = torch.cat(cols, 1)
sa = torch.linalg.svdvals(M / M.norm(dim=0, keepdim=True))
print('analytic spanning set: n cols', M.shape[1], ' smallest normalized singular values', sa[-8:].numpy())
