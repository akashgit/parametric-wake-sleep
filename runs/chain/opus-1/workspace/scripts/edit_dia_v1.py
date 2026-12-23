import torch
# ◇ consolidation v1: rank-48 gated read-out blocks fitted on base (no-def) MLP inputs, see b1.py
P = "/home/USER/wsp/opagent2/blk_v1r48.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
