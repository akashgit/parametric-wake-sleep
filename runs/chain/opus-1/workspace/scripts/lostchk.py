import sys; sys.path.insert(0, '.')
from lib import *
d = load("r2"); meta = d["m"]
ctrl = [j for j in range(len(meta)) if meta[j]["k"] == "ctrl"][::2]
B = torch.load("blk_v1.pt")
B48 = {}
for l in range(24):
    Lyr = M.model.layers[l]
    X = torch.cat([post(l, h_in(d, j, l), mixer(l, h_in(d, j, l)))[3:] for j in ctrl])
    act = torch.nn.functional.silu(X @ Lyr.mlp.gate_proj.weight.T) * (X @ Lyr.mlp.up_proj.weight.T)
    full = act @ Lyr.mlp.down_proj.weight.T
    js = torch.tensor(B[l]["js"])
    l64 = (act[:, js] @ Lyr.mlp.down_proj.weight[:, js].T)
    l48 = (act[:, js[:48]] @ Lyr.mlp.down_proj.weight[:, js[:48]].T)
    occ = torch.tensor(json.load(open("occupied.json"))[str(l)])
    print(f"L{l:2d} |mlp| {full.norm(dim=1).mean():.3f}  lost64 {(l64.norm(dim=1)/full.norm(dim=1)).mean():.4f}  lost48 {(l48.norm(dim=1)/full.norm(dim=1)).mean():.4f}  prev-edit block |out| {(act[:, occ] @ Lyr.mlp.down_proj.weight[:, occ].T).norm(dim=1).mean():.4f}")
    p = B[l]
    B48[l] = dict(js=p["js"][:48], gate=p["gate"][:48], up=p["up"][:48], down=p["down"][:, :48], lam=p["lam"])
torch.save(B48, "blk_v1r48.pt")
