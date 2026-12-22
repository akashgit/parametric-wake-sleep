"""Pretrain B on addition only.   python3 e0c/make_b.py SEED OUTDIR"""
import sys, json
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from common import inputs, score, save_json, D, K

seed, out = int(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
torch.manual_seed(seed)
X, T = inputs(0); X, T = torch.tensor(X), torch.tensor(T)
net = torch.nn.Sequential(torch.nn.Linear(D, 64), torch.nn.ReLU(), torch.nn.Linear(64, K)).double()
opt = torch.optim.Adam(net.parameters(), lr=3e-3, weight_decay=1e-4)
for step in range(3000):
    loss = torch.nn.functional.cross_entropy(net(X), T)
    opt.zero_grad(); loss.backward(); opt.step()
P = {"W0": net[0].weight.detach().numpy().T.copy(), "b0": net[0].bias.detach().numpy().copy(),
     "W1": net[2].weight.detach().numpy().T.copy(), "b1": net[2].bias.detach().numpy().copy()}
P = {k: np.round(v, 4) for k, v in P.items()}  # what the agent sees is exactly what is scored
np.savez(out / "B.npz", **P); save_json(P, out / "B.json")
print(json.dumps({"seed": seed, **score(P)}))
