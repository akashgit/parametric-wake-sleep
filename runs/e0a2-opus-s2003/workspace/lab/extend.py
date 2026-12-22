"""Extend a subspace by NEW directions chosen with the global surrogate ensemble.
python3 extend.py SUB.npz NEW out_prefix NRAND"""
import sys, json, numpy as np, torch
from data import load
from fit import train
sub = np.load(sys.argv[1]); NEW = int(sys.argv[2]); pre = sys.argv[3]; NR = int(sys.argv[4])
c, Q, al0 = sub["c"], sub["Q"], sub["al"]
K = Q.shape[1]
X, Y = load()
print("global data", len(X))
models = [train(X, Y, "tanh", 128, 2, steps=4000, wd=1e-4, seed=s) for s in range(5)]
for m in models:
    for p in m.parameters(): p.requires_grad_(False)
pairs = [(a, b) for a in range(10) for b in range(a, 10)]
A = torch.tensor([p[0] for p in pairs]); Bi = torch.tensor([p[1] for p in pairs]); S = A + Bi
ct = torch.tensor(c, dtype=torch.float32); Qt = torch.tensor(Q, dtype=torch.float32)
P = torch.eye(32) - Qt @ Qt.T
def margins(E):
    Z = E[A] + E[Bi]
    out = []
    for m in models:
        L = m(Z); tgt = L[torch.arange(55), S]; o = L.clone(); o[torch.arange(55), S] = -1e9
        out.append(tgt - o.max(1).values)
    return torch.stack(out)
best = None
torch.manual_seed(1)
for restart in range(5):
    V = (0.1 * torch.randn(32, NEW)).requires_grad_(True)
    al = torch.tensor(al0, dtype=torch.float32).clone().requires_grad_(True)
    ga = (0.1 * torch.randn(10, NEW)).requires_grad_(True)
    opt = torch.optim.Adam([V, al, ga], lr=0.01)
    for it in range(3000):
        Vo = P @ V
        E = ct + al @ Qt.T + ga @ Vo.T
        M = margins(E)
        loss = (torch.nn.functional.softplus((0.3 - M.mean(0)) * 8).mean() + torch.nn.functional.softplus((0.05 - M) * 8).mean()) / 8 \
            + 10 * (torch.relu(E.abs() - 1.49) ** 2).sum()
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        sc = ((M.mean(0) > 0).float().mean().item(), (M.min(0).values > 0).float().mean().item())
    print("restart", restart, sc, flush=True)
    if best is None or sc > best[0]: best = (sc, (P @ V).detach().numpy(), al.detach().numpy(), ga.detach().numpy())
sc, Vo, al, ga = best
# orthonormal basis for new dirs
Qn, Rn = np.linalg.qr(Vo)
ga2 = ga @ Rn.T
Q6 = np.concatenate([Q, Qn], 1)
al6 = np.concatenate([al, ga2], 1)
E = c + al6 @ Q6.T
print("max|E|", np.abs(E).max())
beta = np.array([al6[a] + al6[b] for a, b in pairs])
spread = beta.std(0)
rng = np.random.default_rng(7); pts = []
while len(pts) < NR:
    bb = beta[rng.integers(55)] + rng.normal(0, 0.35, K + NEW) * spread
    if np.abs(2 * c + bb @ Q6.T).max() <= 3: pts.append(bb)
pts = np.array(pts)
np.savez(pre + "_sub.npz", c=c, Q=Q6, al=al6)
Zd = np.clip(2 * c + beta @ Q6.T, -3, 3)
json.dump(Zd.tolist(), open(pre + "_design_sums.json", "w"))
json.dump((2 * c + pts @ Q6.T).tolist(), open(pre + "_rand.json", "w"))
json.dump({"embed": np.clip(E, -1.5, 1.5).tolist()}, open(pre + ".json", "w"))
print("chosen", sc, "spread", spread.round(2))
