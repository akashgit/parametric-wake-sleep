import sys, os; sys.path.insert(0, '.')
from lib import *
NAME = os.environ.get("NAME", "dia_v1"); BLK = os.environ.get("BLK", "blk_v1r48.pt")
Me = model("/home/USER/wsp/edits/" + NAME)
B = torch.load(BLK)
d = load("r2"); ids = d["ids"]; meta = d["m"]
for j in [1, 41, 263, 300]:
    for l in [0, 3, 11, 19, 23]:
        h = h_in(d, j, l); xt = post(l, h, mixer(l, h))
        de = Me.model.layers[l].mlp(xt) - M.model.layers[l].mlp(xt)
        p = B[l]; js = torch.tensor(p["js"]); Lb = M.model.layers[l].mlp
        blk = (torch.nn.functional.silu(xt @ p["gate"].T) * (xt @ p["up"].T)) @ p["down"].T
        lost = (torch.nn.functional.silu(xt @ Lb.gate_proj.weight[js].T) * (xt @ Lb.up_proj.weight[js].T)) @ Lb.down_proj.weight[:, js].T
        pred = blk - lost
        fo = first_tok(ids[j]) or len(ids[j])
        print(meta[j]["k"], meta[j]["src"], l, f"rel err {((de - pred).norm() / pred.norm()).item():.3f}  |blk| after◇ {blk[fo:].norm(dim=1).mean():.3f} before◇ {blk[3:fo].norm(dim=1).mean() if fo > 3 else 0:.3f}")
