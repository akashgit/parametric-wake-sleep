"""SGD baseline: fine-tune B on k labeled subtraction examples (with/without addition replay).
python3 e0c/sgd_baseline.py runs/e0c/B_s1/B.npz"""
import sys, json
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from common import inputs, score, load

P0 = load(sys.argv[1])
Xa, Ta = inputs(0); Xs, Ts = inputs(1)
res = {}
for replay in (False, True):
    for k in (5, 10, 20, 40, 70, 100):
        accs = []
        for r in range(3):
            rng = np.random.default_rng(r); idx = rng.choice(100, k, replace=False)
            W = {n: torch.tensor(v, requires_grad=True) for n, v in P0.items()}
            opt = torch.optim.Adam(W.values(), lr=3e-3)
            X = np.vstack([Xs[idx]] + ([Xa] if replay else [])); T = np.concatenate([Ts[idx]] + ([Ta] if replay else []))
            X, T = torch.tensor(X), torch.tensor(T)
            for _ in range(1500):
                L = torch.relu(X @ W["W0"] + W["b0"]) @ W["W1"] + W["b1"]
                loss = torch.nn.functional.cross_entropy(L, T)
                opt.zero_grad(); loss.backward(); opt.step()
            s = score({n: v.detach().numpy() for n, v in W.items()})
            accs.append((s["sub"], s["add"]))
        a = np.array(accs).mean(0)
        res[f"{'replay' if replay else 'no-replay'} k={k}"] = {"sub": round(a[0], 2), "add_retained": round(a[1], 2)}
print(json.dumps(res, indent=1))
