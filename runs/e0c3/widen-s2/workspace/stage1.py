"""Stage 1: find a private subspace P of the residual stream that B (on addition) never uses."""
import torch, numpy as np, model
from common import *

sd = load_sd()
g = build_model(sd)


@torch.no_grad()
def sites(g, idx):
    x = g.tok(idx) + g.pos(torch.arange(idx.shape[1]))
    out = [x]
    for blk in g.blocks:
        x = x + blk.attn(x); out.append(x)
        x = x + blk.out(torch.relu(blk.fc(blk.ln2(x)))); out.append(x)
    return out


s = data(model.PLUS, 4000, 7)[:, :11]
S = sites(g, s)
tok, pos = sd['tok.weight'], sd['pos.weight']
emb = torch.cat([tok[[i for i in range(13) if i != 11]], pos, torch.ones(1, D)])
# orthonormal basis of complement of embedding span (+ ones)
U, sv, Vt = torch.linalg.svd(emb, full_matrices=True)
r = int((sv > 1e-8 * sv[0]).sum())
comp = Vt[r:]                      # (128-r, 128)
print('embedding span rank', r, 'complement dim', comp.shape[0])
M = torch.zeros(comp.shape[0], comp.shape[0])
for X in S[1:]:
    Y = X.reshape(-1, D) @ comp.T
    M += Y.T @ Y / len(Y)
ev, V = torch.linalg.eigh(M)
K = 32
P = (V[:, :K].T @ comp)            # (K,128) orthonormal, ⊥ emb, ⊥ 1
print('bottom eigenvalues (2nd moment summed over 4 sites):', ev[:K])
print('orthonormal check', (P @ P.T - torch.eye(K)).abs().max().item(), 'ones', (P @ torch.ones(D)).abs().max().item())
torch.save(P, 'P.pt')
