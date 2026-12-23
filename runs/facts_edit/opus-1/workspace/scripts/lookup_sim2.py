# Layer-23 lookup with final-state values. Exact w.r.t. logits given the layer-23 MLP input (no later layers).
# wrapper sets: KAPPA, ALPHAG, SHRINK, LAMG, SCALES, NREP (neurons repurposed; types beyond budget dropped), TRAIN_ALL
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); lm = m.lm_head.weight; gam = 1 + m.model.norm.weight; Ly = m.model.layers[23]
rows = pickle.load(open('lk_rows.pkl', 'rb')); V = torch.as_tensor(np.load('lk_Vfinal.npy')); HS = torch.as_tensor(np.load('lk_HS23.npy'))
EOS = tok().convert_tokens_to_ids('<|im_end|>')
lat = np.array([r['kind'].endswith('latent') and (not DROP_EOS or r['tgt'] != EOS) for r in rows]); held = np.array([r['grp'] == 'A3' for r in rows]) & (not TRAIN_ALL) & lat
types = sorted({r['typ'] for r, l in zip(rows, lat) if l}); tid = {t: i for i, t in enumerate(types)}
ty = np.array([tid.get(r['typ'], -1) for r in rows]); tg = torch.tensor([r['tgt'] for r in rows])
zl = np.load('lk_L23.npz'); X = torch.as_tensor(zl['X'].astype(np.float32)); G = torch.as_tensor(zl['G'].astype(np.float32)); imp = zl['imp']
# generic texts at layer 23 (gsm solutions + new-doc QA) for side-effect proxy
meta1 = json.load(open('r1_meta.json')); off1, _ = offsets('r1')
gt = [i for i, mm in enumerate(meta1) if mm['kind'] in ('G_gsm', 'G_newdoc')]
Hg = []
for ti in gt:
    s = np.asarray(H(22, 'r1')[off1[ti]:off1[ti + 1]], dtype=np.float32)
    hm = torch.as_tensor(s) + mixer(23, s); Hg.append(hm)
Hg = torch.cat(Hg); Xg = Ly.post_attention_layernorm(Hg)
phig = torch.nn.functional.silu(Ly.mlp.gate_proj(Xg)) * Ly.mlp.up_proj(Xg); h23g = Hg + Ly.mlp.down_proj(phig)
nt_all = len({r['typ'] for r, l in zip(rows, lat) if l}); NREP = min(NREP, nt_all)
rep = np.argsort(imp)[:NREP]  # neurons to repurpose
Wdn = Ly.mlp.down_proj.weight.detach().clone()
keepn = np.setdiff1d(np.arange(3584), rep)
removed = phig[:, rep] @ Wdn[:, rep].T
if COMP is not None:
    # refit kept neurons' down_proj on generic rows (G) so that the MLP output is preserved without the repurposed neurons
    xg2 = G; ph2 = torch.nn.functional.silu(Ly.mlp.gate_proj(xg2)) * Ly.mlp.up_proj(xg2)
    PK, PR = ph2[:, keepn].double(), ph2[:, rep].double()
    Ckk = PK.T @ PK; Crk = PR.T @ PK
    dWK = (Wdn[:, rep].double() @ Crk) @ torch.linalg.inv(Ckk + COMP * torch.trace(Ckk) / len(keepn) * torch.eye(len(keepn), dtype=torch.float64))
    dWK = dWK.float()
    newK = (Wdn[:, keepn] + dWK).bfloat16().float()
    removed = phig[:, rep] @ Wdn[:, rep].T - phig[:, keepn] @ (newK - Wdn[:, keepn]).T
    print('compensation |dWK|', float(dWK.norm()), 'bf16 loss', float(((newK - Wdn[:, keepn]) - dWK).norm() / dWK.norm()))
def top1(h): return ((h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T).argmax(-1)
base_g = top1(h23g)
print('types', len(types), 'NREP', NREP, 'generic rows', len(Hg), 'top1 change from removing neurons only:', float((top1(h23g - removed) != base_g).float().mean()))
train = lat & ~held
mu = torch.cat([X[train], G]).mean(0)
nt = len(types); cent = torch.zeros(nt, 1024); cnt = torch.zeros(nt)
cent.index_add_(0, torch.as_tensor(ty[train]), X[train]); cnt.index_add_(0, torch.as_tensor(ty[train]), torch.ones(int(train.sum())))
have = cnt > 0; cent[have] /= cnt[have, None]
Wd = X[train] - cent[torch.as_tensor(ty[train])]; Cw = Wd.T @ Wd / len(Wd); Gc = G - G.mean(0); Cg = Gc.T @ Gc / len(G)
C = Cw + ALPHAG * Cg; C += SHRINK * torch.trace(C) / 1024 * torch.eye(1024)
A = (cent - mu) @ torch.linalg.inv(C.double()).float(); mh = mu / mu.norm(); A = A - (A @ mh)[:, None] * mh[None]
A = A * (KAPPA / ((cent - mu) * A).sum(1).clamp(min=1e-6))[:, None]; A[~have] = 0
if nt > NREP:  # budget: keep the NREP types with most training rows
    keep = torch.argsort(cnt, descending=True)[:NREP]; A = A[keep]; kept = set(keep.tolist())
else: kept = set(range(nt))
def acts(Xx): z = Xx @ A.T; return torch.nn.functional.silu(z) * z
Ftr, Fco, Fg = acts(X[train]), acts(X[~lat]), acts(G)
M = Ftr.T @ Ftr + Fco.T @ Fco + LAMG * Fg.T @ Fg * (len(Ftr) / len(Fg)); M += 1e-4 * torch.trace(M) / M.shape[0] * torch.eye(M.shape[0])
D = torch.linalg.solve(M.double(), (Ftr.T @ V[train]).double()).float().T
ev = held if held.any() else train
Fh = acts(X[ev]); P = Fh @ D.T
Pg = acts(Xg) @ D.T
evi = np.where(ev)[0]
for sc in SCALES:
    pred = top1(HS[ev] + sc * P); ok = (pred == tg[ev]).numpy()
    off0 = np.array([rows[i]['typ'][3] == 0 for i in evi])
    # full-answer exactness per held-out turn (teacher-forced)
    byg = {}
    for i, o in zip(evi, ok): byg.setdefault(rows[i]['g'], []).append(o)
    full = np.mean([all(v) for v in byg.values()])
    gch = float((top1(h23g - removed + sc * Pg) != base_g).float().mean())
    print(f'kappa={KAPPA} scale={sc}: eval rows top1 {ok.mean():.3f} (p0 {ok[off0].mean():.3f}, cont {ok[~off0].mean():.3f}) full-answer {full:.3f} | generic top1 changed {gch:.4f}', flush=True)
pickle.dump(dict(A=A, D=D, rep=rep), open('lk23_design.pkl', 'wb'))
