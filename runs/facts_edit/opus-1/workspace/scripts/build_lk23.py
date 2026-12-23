# Build layer-23 lookup memory ("gated MLP key->value blocks") from all training rows and save new layer-23 MLP weights.
# wrapper sets: KAPPA, ALPHAG, SHRINK, LAMG, SCALE, COMP, NAME, (optional) EXTRA_LAYER_TYPES filter
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); lm = m.lm_head.weight; gam = 1 + m.model.norm.weight; Ly = m.model.layers[23]
T = tok(); EOS = T.convert_tokens_to_ids('<|im_end|>')
rows = pickle.load(open('lk_rows.pkl', 'rb')); V = torch.as_tensor(np.load('lk_Vfinal.npy')); HS = torch.as_tensor(np.load('lk_HS23.npy'))
islat = np.array([r['kind'].endswith('latent') for r in rows]); iseos = np.array([r['tgt'] == EOS for r in rows])
use = islat & ~iseos                 # rows that get a stored value
zero = ~islat                        # cot rows: lookups must stay silent there
types = sorted({r['typ'] for r, u in zip(rows, use) if u}); tid = {t: i for i, t in enumerate(types)}
ty = np.array([tid.get(r['typ'], -1) for r in rows]); tg = torch.tensor([r['tgt'] for r in rows])
zl = np.load('lk_L23.npz'); X = torch.as_tensor(zl['X'].astype(np.float32)); G = torch.as_tensor(zl['G'].astype(np.float32)); imp = zl['imp']
nt = len(types); print('types', nt, 'rows used', use.sum())
mu = torch.cat([X[use], G]).mean(0)
cent = torch.zeros(nt, 1024); cnt = torch.zeros(nt)
cent.index_add_(0, torch.as_tensor(ty[use]), X[use]); cnt.index_add_(0, torch.as_tensor(ty[use]), torch.ones(int(use.sum())))
cent /= cnt[:, None]
Wd = X[use] - cent[torch.as_tensor(ty[use])]; Cw = Wd.T @ Wd / len(Wd); Gc = G - G.mean(0); Cg = Gc.T @ Gc / len(G)
C = Cw + ALPHAG * Cg; C += SHRINK * torch.trace(C) / 1024 * torch.eye(1024)
A = (cent - mu) @ torch.linalg.inv(C.double()).float(); mh = mu / mu.norm(); A = A - (A @ mh)[:, None] * mh[None]
A = A * (KAPPA / ((cent - mu) * A).sum(1).clamp(min=1e-6))[:, None]
A = A.bfloat16().float()             # what the saved model will actually use
def acts(Xx): z = Xx @ A.T; return torch.nn.functional.silu(z) * z
Fu, Fz, Fg = acts(X[use]), acts(X[zero]), acts(G)
M = Fu.T @ Fu + Fz.T @ Fz + LAMG * Fg.T @ Fg * (len(Fu) / len(Fg)); M += 1e-4 * torch.trace(M) / nt * torch.eye(nt)
D = torch.linalg.solve(M.double(), (Fu.T @ V[use]).double()).float().T * SCALE
# repurpose least-important neurons; compensate kept neurons' down_proj on generic rows
rep = np.sort(np.argsort(imp)[:nt]); keepn = np.setdiff1d(np.arange(3584), rep)
Wg, Wu, Wdn = (Ly.mlp.gate_proj.weight.detach().clone(), Ly.mlp.up_proj.weight.detach().clone(), Ly.mlp.down_proj.weight.detach().clone())
ph = torch.nn.functional.silu(G @ Wg.T) * (G @ Wu.T)
PK, PR = ph[:, keepn].double(), ph[:, rep].double(); Ckk = PK.T @ PK
dWK = ((Wdn[:, rep].double() @ (PR.T @ PK)) @ torch.linalg.inv(Ckk + COMP * torch.trace(Ckk) / len(keepn) * torch.eye(len(keepn), dtype=torch.float64))).float()
nWg, nWu, nWd = Wg.clone(), Wu.clone(), Wdn.clone()
nWg[rep] = A; nWu[rep] = A; nWd[:, rep] = D; nWd[:, keepn] = Wdn[:, keepn] + dWK
nWg, nWu, nWd = nWg.bfloat16().float(), nWu.bfloat16().float(), nWd.bfloat16().float()
# checks with the actual new MLP
def newmlp(x): return (torch.nn.functional.silu(x @ nWg.T) * (x @ nWu.T)) @ nWd.T
def oldmlp(x): return (torch.nn.functional.silu(x @ Wg.T) * (x @ Wu.T)) @ Wdn.T
def top1(h): return ((h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T).argmax(-1)
for name, msk in (('train answer rows', use), ('cot rows', zero)):
    idx = np.where(msk)[0][:6000]; x = X[idx]
    h_new = HS[idx] + newmlp(x) - oldmlp(x)
    print(name, 'top1 == teacher-forced token:', float((top1(h_new) == tg[idx]).float().mean()), ' (unedited:', float((top1(HS[idx]) == tg[idx]).float().mean()), ')')
meta1 = json.load(open('r1_meta.json')); off1, _ = offsets('r1')
gt = [i for i, mm in enumerate(meta1) if mm['kind'] in ('G_gsm', 'G_newdoc')]
chg = [];
for ti in gt:
    s = np.asarray(H(22, 'r1')[off1[ti]:off1[ti + 1]], dtype=np.float32); hm = torch.as_tensor(s) + mixer(23, s)
    x = Ly.post_attention_layernorm(hm); chg.append((top1(hm + newmlp(x)) != top1(hm + oldmlp(x))).float())
print('generic top1 changed:', float(torch.cat(chg).mean()))
np.savez(f'lk23_{NAME}.npz', gate=nWg.bfloat16().float().numpy(), up=nWu.numpy(), down=nWd.numpy(), rep=rep)
pickle.dump(dict(types=types, rep=rep, mu=mu, A=A, D=D), open(f'lk23_{NAME}_design.pkl', 'wb'))
print('saved', NAME)
