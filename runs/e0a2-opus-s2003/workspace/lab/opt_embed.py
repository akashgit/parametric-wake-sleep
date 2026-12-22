"""Design embedding on a surrogate ensemble.
python3 opt_embed.py NAME MODE(free|line) BOUND [init.json]
 -> NAME.json (embed), NAME_sums.json (55 unique sums a<=b), NAME_predmargin.npy"""
import sys, json, numpy as np, torch
from data import load
from fit import train
name, mode, bound = sys.argv[1], sys.argv[2], float(sys.argv[3])
init = sys.argv[4] if len(sys.argv) > 4 else None
TR = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
X, Y = load()
NE = 5
models = [train(X, Y, "tanh", 64, 1, steps=3000, wd=1e-3, seed=s) for s in range(NE)]
for m in models:
    for p in m.parameters(): p.requires_grad_(False)
pairs = [(a, b) for a in range(10) for b in range(a, 10)]
A = torch.tensor([p[0] for p in pairs]); B = torch.tensor([p[1] for p in pairs]); S = A + B
IDX = torch.arange(10, dtype=torch.float32)[:, None]

K = int(mode[4:]) if mode.startswith("rank") else 0
def embed(raw):
    if K:
        c = raw[0:1, :32]; U = raw[1:1 + K, :32]; al = raw[1 + K:11 + K, :K]
        return c + al @ U  # bound enforced by penalty
    else:
        r = raw[0:1] + IDX * raw[1:2] * 0.3 if mode == "line" else raw
    return bound * torch.tanh(r / bound)

def margins(E):
    Z = torch.clamp(E[A] + E[B], -3, 3)
    out = []
    for m in models:
        L = m(Z)
        tgt = L[torch.arange(len(S)), S]
        other = L.clone(); other[torch.arange(len(S)), S] = -1e9
        out.append(tgt - other.max(1).values)
    return torch.stack(out)

torch.manual_seed(0)
nrow = 2 if mode == "line" else (11 + K if K else 10)
best = None
for restart in range(1 if init else 6):
    if init:
        e = torch.tensor(json.load(open(init))["embed"], dtype=torch.float32).clamp(-bound * 0.999, bound * 0.999)
        r0 = bound * torch.atanh(e / bound)
        if mode == "line":
            r0 = torch.stack([r0[0], (r0[1] - r0[0]) / 0.3])
    else:
        r0 = 0.5 * torch.randn(nrow, 32)
    raw = r0.clone().requires_grad_(True)
    opt = torch.optim.Adam([raw], lr=0.02)
    for it in range(4000):
        M = margins(embed(raw))
        loss = (torch.nn.functional.softplus((0.4 - M.mean(0)) * 8).mean()
                + 1.0 * torch.nn.functional.softplus((0.1 - M) * 8).mean()) / 8
        if K:
            loss = loss + 10 * (torch.relu(embed(raw).abs() - bound * 0.98) ** 2).sum()
        if init:
            loss = loss + TR * ((embed(raw) - e) ** 2).sum(1).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        E = embed(raw).clamp(-bound, bound); M = margins(E)
        if K: np.save(name + "_raw%d.npy" % restart, raw.numpy())
        score = ((M.mean(0) > 0).float().mean().item(), (M.min(0).values > 0).float().mean().item())
    print("restart", restart, "frac correct (mean-ens, all-models) %.3f %.3f" % score, flush=True)
    if best is None or score > best[0]:
        best = (score, E.clone(), M.clone())
score, E, M = best
json.dump({"embed": E.tolist()}, open(name + ".json", "w"))
json.dump((E[A] + E[B]).tolist(), open(name + "_sums.json", "w"))
np.save(name + "_predmargin.npy", M.numpy())
print("chosen", score)
