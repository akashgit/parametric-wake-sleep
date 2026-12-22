"""SGD baseline: fine-tune B on k subtraction examples, with addition replay.  python3 e0c3/sgd_baseline.py B.pt"""
import sys, json, numpy as np, torch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from model import GPT, make, accuracy, PLUS, MINUS
dev = "mps" if torch.backends.mps.is_available() else "cpu"
res = {}
for k in (10, 100, 1000, 10000):
    rng = np.random.default_rng(k)
    a = rng.integers(0, 1000, k); b = rng.integers(0, 1000, k); a, b = np.maximum(a, b), np.minimum(a, b)
    sub = make(a, b, MINUS)
    m = GPT(); m.load_state_dict(torch.load(sys.argv[1])); m = m.to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=3e-4, weight_decay=0.0)
    for step in range(2000):
        i = torch.as_tensor(rng.integers(0, k, 256))
        add = make(rng.integers(0, 1000, 256), rng.integers(0, 1000, 256), PLUS)
        s = torch.cat([sub[i], add]).to(dev)
        loss = torch.nn.functional.cross_entropy(m(s[:, :-1])[:, 7:].reshape(-1, 13), s[:, 8:].reshape(-1))
        opt.zero_grad(); loss.backward(); opt.step()
    m = m.cpu().eval()
    res[f"k={k}"] = {"sub_heldout": round(accuracy(m, MINUS), 3), "add_retained": round(accuracy(m, PLUS), 3)}
    print(k, res[f"k={k}"], flush=True)
print(json.dumps(res))
