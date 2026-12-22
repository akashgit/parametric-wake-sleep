"""Pretrain B on 3-digit addition only.   python3 e0c3/train.py SEED OUTDIR"""
import sys, json, numpy as np, torch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from model import GPT, make, accuracy, PLUS, MINUS
seed, out = int(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
dev = "mps" if torch.backends.mps.is_available() else "cpu"
torch.manual_seed(seed); rng = np.random.default_rng(seed)
m = GPT().to(dev); opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=0.1)
steps = 8000; sched = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=steps)
for step in range(steps):
    s = make(rng.integers(0, 1000, 512), rng.integers(0, 1000, 512), PLUS).to(dev)
    logits = m(s[:, :-1])
    loss = torch.nn.functional.cross_entropy(logits[:, 7:].reshape(-1, 13), s[:, 8:].reshape(-1))  # answer tokens only
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if step % 2000 == 0: print(step, round(loss.item(), 4), flush=True)
m = m.cpu().eval()
torch.save(m.state_dict(), out / "B.pt")
print(json.dumps({"seed": seed, "add_acc": accuracy(m, PLUS), "sub_acc": accuracy(m, MINUS),
                  "params": sum(p.numel() for p in m.parameters())}))
