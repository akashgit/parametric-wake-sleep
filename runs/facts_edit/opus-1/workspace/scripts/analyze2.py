# Direct-effect estimate at p0 of held-out phrasing (A3): add the (predicted or true) doc reads of all layers to the
# student's final pre-norm state and read the answer-token rank through final norm + lm_head (ignores downstream effects).
# wrapper sets: ACC, LAM, MU, LAYERS_USE
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); lm = m.lm_head.weight; gam = 1 + m.model.norm.weight
TM = pickle.load(open('turnmeta.pkl', 'rb')); tpos = np.load('tv/tpos.npy')
def solve(A, B, G, nw, ng, lam, mu):
    M = torch.as_tensor(A, dtype=torch.float64) + lam * (nw / ng) * torch.as_tensor(G, dtype=torch.float64)
    M += mu * torch.trace(M) / M.shape[0] * torch.eye(M.shape[0], dtype=torch.float64)
    return torch.linalg.solve(M, torch.as_tensor(B, dtype=torch.float64).T).T.float()
z23 = np.load(f'{ACC}_L23.npz'); g = z23['p0_g']; h23 = torch.as_tensor(z23['p0_h23'])
pred = torch.zeros_like(h23); true = torch.zeros_like(h23)
for l in LAYERS_USE:
    z = np.load(f'{ACC}_L{l}.npz'); assert (z['p0_g'] == g).all()
    dW = solve(z['A'] - z['A3'], z['B'] - z['B3'], z['G'], float(z['nw']), float(z['ng']), LAM, MU)
    pred += torch.as_tensor(z['p0_phi']) @ dW.T
    V = np.load(f'tv/L{l}.npy', mmap_mode='r')
    true += torch.as_tensor(np.stack([np.asarray(V[tpos[gg] + TM[gg]['p0'] - 3], dtype=np.float32) for gg in g]))
tgt = torch.tensor([TM[gg]['ids'][TM[gg]['p0'] + 1] for gg in g])
def ranks(h):
    hn = h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam
    lg = hn @ lm.T; return (lg > lg.gather(1, tgt[:, None])).sum(1).numpy()
T = tok()
base_top = (h23 / h23.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T
print('student base top tokens at p0:', [T.decode([int(x)]) for x in base_top.argmax(-1)[:12]])
cos = torch.nn.functional.cosine_similarity(pred, true, dim=-1)
print(f'|true sum|={float(true.norm(dim=-1).mean()):.2f} |pred sum|={float(pred.norm(dim=-1).mean()):.2f} |h23|={float(h23.norm(dim=-1).mean()):.2f} cos(pred,true)={float(cos.mean()):.3f}')
for name, add in (('none', 0 * pred), ('true x1', true), ('true x2', 2 * true), ('pred x1', pred), ('pred x2', 2 * pred), ('pred x3', 3 * pred)):
    r = ranks(h23 + add)
    print(f'{name:8s} answer-token rank: median {np.median(r):.0f}  top1 {np.mean(r == 0):.3f}  top10 {np.mean(r < 10):.3f}')
