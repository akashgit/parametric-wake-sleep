"""Local surrogate in a K-dim affine subspace z = 2c + beta Q^T.
python3 local.py SUB.npz OUTNAME pairs...(in,out json)  : CV report, then optimize alpha -> OUTNAME.json / _sums.json"""
import sys, json, numpy as np, torch
sub = np.load(sys.argv[1]); out = sys.argv[2]
files = sys.argv[3:]
c, Q, al0 = sub["c"], sub["Q"], sub["al"]
K = Q.shape[1]
Xs, Ys = [], []
for i in range(0, len(files), 2):
    Z = np.array(json.load(open(files[i]))); L = np.array([o["logits"] for o in json.load(open(files[i + 1]))["outputs"]])
    beta = (Z - 2 * c) @ Q
    resid = np.abs(Z - 2 * c - beta @ Q.T).max()
    assert resid < 1e-3, resid
    Xs.append(beta); Ys.append(L)
X = np.concatenate(Xs); Y = np.concatenate(Ys)
print("n points", len(X))
mu, sd = X.mean(0), X.std(0)

def fit(Xtr, Ytr, H=64, seed=0, steps=3000, wd=1e-4):
    torch.manual_seed(seed)
    m = torch.nn.Sequential(torch.nn.Linear(K, H), torch.nn.Tanh(), torch.nn.Linear(H, H), torch.nn.Tanh(), torch.nn.Linear(H, 19))
    Xt = torch.tensor((Xtr - mu) / sd, dtype=torch.float32); Yt = torch.tensor(Ytr, dtype=torch.float32)
    opt = torch.optim.Adam(m.parameters(), lr=3e-3, weight_decay=wd)
    sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    for _ in range(steps):
        opt.zero_grad(); l = ((m(Xt) - Yt) ** 2).mean(); l.backward(); opt.step(); sch.step()
    for p in m.parameters(): p.requires_grad_(False)
    return m

pred = lambda m, B: m((B - torch.tensor(mu, dtype=torch.float32)) / torch.tensor(sd, dtype=torch.float32))
# 5-fold CV
rng = np.random.default_rng(0); idx = rng.permutation(len(X)); folds = np.array_split(idx, 5)
P = np.zeros_like(Y)
for f in folds:
    tr = np.setdiff1d(idx, f)
    m = fit(X[tr], Y[tr])
    P[f] = pred(m, torch.tensor(X[f], dtype=torch.float32)).numpy()
print("CV rmse %.3f  (logit std %.3f)  CV argmax acc %.2f" % (np.sqrt(((P - Y) ** 2).mean()), Y.std(), (P.argmax(1) == Y.argmax(1)).mean()))

models = [fit(X, Y, seed=s) for s in range(5)]
pairs = [(a, b) for a in range(10) for b in range(a, 10)]
A = torch.tensor([p[0] for p in pairs]); Bi = torch.tensor([p[1] for p in pairs]); S = A + Bi
W = torch.tensor([1.0 if a == b else 2.0 for a, b in pairs]); W = W / W.mean()
ct = torch.tensor(c, dtype=torch.float32); Qt = torch.tensor(Q, dtype=torch.float32)
Xt = torch.tensor(X, dtype=torch.float32)
def margins(al):
    beta = al[A] + al[Bi]
    res = []
    for m in models:
        L = pred(m, beta)
        tgt = L[torch.arange(55), S]; o = L.clone(); o[torch.arange(55), S] = -1e9
        res.append(tgt - o.max(1).values)
    return torch.stack(res), beta
import os
TRUST = float(os.path.exists("trust.txt") and open("trust.txt").read() or 0.5)
FREEZE = int(open('freeze.txt').read()) if os.path.exists('freeze.txt') else -1
best = None
for restart in range(5):
    al = torch.tensor(al0, dtype=torch.float32)
    if restart: al = al + 0.3 * torch.randn_like(al) * torch.tensor(sd, dtype=torch.float32) / 2
    al = al.clone().requires_grad_(True)
    opt = torch.optim.Adam([al], lr=0.01)
    for it in range(3000):
        M, beta = margins(al)
        E = ct + al @ Qt.T
        # stay near sampled data: distance from each beta to nearest data point (in sd units)
        d = torch.cdist((beta - torch.tensor(mu)) / torch.tensor(sd), (Xt - torch.tensor(mu)) / torch.tensor(sd)).min(1).values
        loss = ((torch.nn.functional.softplus((0.3 - M.mean(0)) * 8) * W).mean() + (torch.nn.functional.softplus((0.05 - M) * 8) * W).mean()) / 8 \
            + 10 * (torch.relu(E.abs() - 1.49) ** 2).sum() + 0.05 * (torch.relu(d - TRUST) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step()
        if FREEZE >= 0:
            with torch.no_grad(): al[FREEZE] = torch.tensor(al0[FREEZE], dtype=torch.float32)
    with torch.no_grad():
        M, beta = margins(al)
        sc = ((((M.mean(0) > 0).float()) * W).mean().item(), (M.min(0).values > 0).float().mean().item())
    print("restart", restart, "pred frac correct (mean, all) %.3f %.3f" % sc, flush=True)
    if best is None or sc > best[0]: best = (sc, al.detach().clone(), M.clone())
sc, al, M = best
E = np.clip((ct + al @ Qt.T).numpy(), -1.5, 1.5)
json.dump({"embed": E.tolist()}, open(out + ".json", "w"))
json.dump([(E[a] + E[b]).tolist() for a, b in pairs], open(out + "_sums.json", "w"))
np.save(out + "_predmargin.npy", M.numpy())
np.savez(out + "_sub.npz", c=c, Q=Q, al=al.numpy())
print("chosen", sc)
