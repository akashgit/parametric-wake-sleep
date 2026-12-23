# Closed-form ridge solve of per-layer down_proj updates from accumulated statistics.
# wrapper sets: LAMS (list), MU, LAYERS, SAVE (name or None), LAM_SAVE, SCALE (dict layer->scale, optional), ACC (prefix)
import numpy as np, torch, json, sys, time
sys.path.insert(0, '.')
torch.set_num_threads(80)
from safetensors import safe_open
import glob, os
ACC = globals().get('ACC', 'acc')
# base down_proj weights (bf16)
from lib import model
m = model()
Wd = {l: m.model.layers[l].mlp.down_proj.weight.detach().float() for l in range(24)}
def solve(A, B, G, nw, ng, lam, mu):
    M = torch.as_tensor(A, dtype=torch.float64) + lam * (nw / ng) * torch.as_tensor(G, dtype=torch.float64)
    M += mu * torch.trace(M) / M.shape[0] * torch.eye(M.shape[0], dtype=torch.float64)
    X = torch.linalg.solve(M, torch.as_tensor(B, dtype=torch.float64).T)  # M symmetric
    return X.T.float()
def bf16_eff(l, dW):
    return (Wd[l] + dW).bfloat16().float() - Wd[l]
out = {}
for l in LAYERS:
    z = np.load(f'{ACC}_L{l}.npz')
    A, B, G, nw, ng, A3, B3 = z['A'], z['B'], z['G'], float(z['nw']), float(z['ng']), z['A3'], z['B3']
    kp = torch.as_tensor(z['k_phi'].astype(np.float32)); kr = torch.as_tensor(z['k_r'])
    Gt = torch.as_tensor(G, dtype=torch.float32)
    rr = float((kr ** 2).sum())
    for lam in LAMS:
        dW = solve(A, B, G, nw, ng, lam, MU)
        dWh = solve(A - A3, B - B3, G, nw, ng, lam, MU)
        dWq = bf16_eff(l, dW)
        r2 = lambda D: 1 - float(((kp @ D.T - kr) ** 2).sum()) / rr
        gen = float(torch.einsum('ij,jk,ik->', dW, Gt, dW)) / ng
        print(f'L{l:2d} lam={lam:<6} R2 train={r2(dW):.3f} heldout={r2(dWh):.3f} bf16={r2(dWq):.3f} quantErr={float((dWq - dW).norm() / dW.norm()):.3f} '
              f'|r|^2={rr / kr.shape[0]:.4f} generic|dW phi|^2={gen:.5f} |dW|={float(dW.norm()):.3f} |W|={float(Wd[l].norm()):.1f}', flush=True)
        if SAVE and lam == LAM_SAVE:
            out[f'L{l}'] = (dW * globals().get('SCALE', {}).get(l, 1.0)).numpy()
if SAVE:
    np.savez(f'dW_{SAVE}.npz', **out); print('saved', SAVE, list(out))
