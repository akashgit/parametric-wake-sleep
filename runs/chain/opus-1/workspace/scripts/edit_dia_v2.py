import torch
# ◇ consolidation v2: rank-48 gated read-out blocks, KL-importance-weighted fit incl. decision-point data (b2.py)
P = "/home/USER/wsp/opagent2/blk_v2.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
