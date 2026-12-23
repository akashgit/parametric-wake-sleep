# Simulate lookup neurons (one per answer-only row type) at layer L; evaluate on held-out phrasing A3.
# wrapper sets: LAYERS, KAPPAS, ALPHAG, SHRINK, LAMG
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); lm = m.lm_head.weight; gam = 1 + m.model.norm.weight
rows = pickle.load(open('lk_rows.pkl', 'rb')); V = torch.as_tensor(np.load('lk_V.npy'))
lat = np.array([r['kind'].endswith('latent') for r in rows]); held = np.array([r['grp'] == 'A3' for r in rows])
types = sorted({r['typ'] for r, l in zip(rows, lat) if l}); tid = {t: i for i, t in enumerate(types)}
ty = np.array([tid.get(r['typ'], -1) for r in rows])
z23 = np.load('acc2_L23.npz'); p0g = {int(g): i for i, g in enumerate(z23['p0_g'])}; h23 = torch.as_tensor(z23['p0_h23'])
p0rows = [i for i, r in enumerate(rows) if held[i] and r['typ'][3] == 0 and r['g'] in p0g]
print('types', len(types), 'answer-only rows', lat.sum(), 'held-out rows', held.sum(), 'p0 held rows', len(p0rows))
def design(X, G, train, kappa, alphag, shrink):
    mu = torch.cat([X[train], G]).mean(0)
    nt = len(types); cent = torch.zeros(nt, X.shape[1]); cnt = torch.zeros(nt)
    cent.index_add_(0, torch.as_tensor(ty[train]), X[train]); cnt.index_add_(0, torch.as_tensor(ty[train]), torch.ones(int(train.sum())))
    have = cnt > 0; cent[have] /= cnt[have, None]
    W = X[train] - cent[torch.as_tensor(ty[train])]
    Cw = W.T @ W / len(W); Gc = G - G.mean(0); Cg = Gc.T @ Gc / len(G)
    C = Cw + alphag * Cg; C += shrink * torch.trace(C) / C.shape[0] * torch.eye(C.shape[0])
    Ci = torch.linalg.inv(C.double()).float()
    A = (cent - mu) @ Ci                       # [nt, d]
    mh = mu / mu.norm(); A = A - (A @ mh)[:, None] * mh[None]   # orthogonal to mean -> centered score without bias
    sc = ((cent - mu) * A).sum(1); A = A * (kappa / sc.clamp(min=1e-6))[:, None]
    A[~have] = 0
    return A
def acts(X, A):
    z = X @ A.T; return torch.nn.functional.silu(z) * z
for L in LAYERS:
    zl = np.load(f'lk_L{L}.npz'); X = torch.as_tensor(zl['X'].astype(np.float32)); G = torch.as_tensor(zl['G'].astype(np.float32))
    train = lat & ~held
    for kappa in KAPPAS:
        A = design(X, G, train, kappa, ALPHAG, SHRINK)
        Ftr = acts(X[train], A); Fco = acts(X[~lat], A); Fg = acts(G, A)
        # ridge for down vectors: targets V on train rows, 0 on cot rows and generic rows
        M = Ftr.T @ Ftr + Fco.T @ Fco + LAMG * Fg.T @ Fg * (len(Ftr) / len(Fg)); M += 1e-4 * torch.trace(M) / M.shape[0] * torch.eye(M.shape[0])
        D = torch.linalg.solve(M.double(), (Ftr.T @ V[train]).double()).float().T   # [1024, nt]
        Fh = acts(X[held], A); P = Fh @ D.T; Vh = V[held]
        r2 = 1 - float(((P - Vh) ** 2).sum() / (Vh ** 2).sum()); cos = float(torch.nn.functional.cosine_similarity(P, Vh, dim=-1).mean())
        cls = float((Fh.argmax(1).numpy() == ty[held]).mean())
        gen = float((Fg @ D.T).pow(2).sum(1).mean()); cot = float((Fco @ D.T).pow(2).sum(1).mean())
        # direct effect at p0 of held-out rows
        idx = [np.where(np.where(held)[0] == i)[0][0] for i in p0rows]
        hh = torch.stack([h23[p0g[rows[i]['g']]] for i in p0rows]); tg = torch.tensor([rows[i]['tgt'] for i in p0rows])
        res = {}
        for name, add in (('none', 0), ('true', Vh[idx]), ('lookup', P[idx]), ('lookup x1.5', 1.5 * P[idx])):
            h = hh + add; hn = h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam; lg = hn @ lm.T
            rk = (lg > lg.gather(1, tg[:, None])).sum(1).numpy(); res[name] = (round(float(np.mean(rk == 0)), 3), round(float(np.mean(rk < 10)), 3))
        print(f'L{L} kappa={kappa} heldout: R2={r2:.3f} cos={cos:.3f} lookup-class-acc={cls:.3f} |gen out|^2={gen:.4f} |cot out|^2={cot:.3f} |V|^2={float((Vh**2).sum(1).mean()):.2f}  p0 top1/top10: {res}', flush=True)
