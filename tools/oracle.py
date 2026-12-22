"""White-box oracle: with FULL access to B's weights (dumped after a run), how well can the task be solved at all?
This is an existence check / upper bound, never available to the agent.

  python3 tools/oracle.py runs/<run>/B_weights.npz configs/<config>.json
"""
import json, sys
import numpy as np
import torch

w = np.load(sys.argv[1]); cfg = json.load(open(sys.argv[2]))
L = len([k for k in w.files if k.startswith("W")])
W = [torch.tensor(w[f"W{i}"]) for i in range(L)]; b = [torch.tensor(w[f"b{i}"]) for i in range(L)]
inj, n, m, margin = cfg.get("inject_layer", 0), cfg["n_symbols"], cfg.get("max_abs", 3.0), cfg.get("margin", 0.0)
pairs = [(x, y) for x in range(n) for y in range(n)]
target = torch.tensor([x + y for x, y in pairs])

def fwd(h):
    for i in range(inj, L):
        h = h @ W[i] + b[i]
        if i < L - 1: h = torch.tanh(h)
    return h

def score(logits):
    top2 = logits.topk(2, 1).values
    ok = (logits.argmax(1) == target) & ((top2[:, 0] - top2[:, 1]) >= margin)
    return ok.double().mean().item()

torch.manual_seed(0)
best = 0
for restart in range(5):
    if cfg["mode"] == "separable":
        P = (torch.rand(n, W[inj].shape[0], dtype=torch.float64) - 0.5).requires_grad_()
        make = lambda: torch.stack([P[x] + P[y] for x, y in pairs]).clamp(-m, m)
    else:
        P = (torch.rand(2 * n - 1, W[inj].shape[0], dtype=torch.float64) - 0.5).requires_grad_()
        make = lambda: P[target].clamp(-m, m)
    opt = torch.optim.Adam([P], lr=0.05)
    for step in range(3000):
        logits = fwd(make())
        # cross-entropy plus a hinge that pushes the margin past the threshold
        corr = logits.gather(1, target[:, None]).squeeze(1)
        other = logits.masked_fill(torch.nn.functional.one_hot(target, logits.shape[1]).bool(), -1e9).max(1).values
        loss = torch.nn.functional.cross_entropy(logits, target) + torch.relu(margin + 0.2 - (corr - other)).mean()
        opt.zero_grad(); loss.backward(); opt.step()
        with torch.no_grad(): P.clamp_(-m / (2 if cfg["mode"] == "separable" else 1), m / (2 if cfg["mode"] == "separable" else 1))
    with torch.no_grad(): s = score(fwd(make()))
    best = max(best, s)
    print(f"restart {restart}: white-box accuracy {s:.2f}")
print(f"BEST white-box accuracy: {best:.2f}  (mode={cfg['mode']}, margin={margin})")
