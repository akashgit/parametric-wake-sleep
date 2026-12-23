import torch
# ◇ consolidation v10: v9 with a third on-policy correction step of all 59 block output vectors per layer (b8.py on dia_v9 states)
P = "/home/USER/wsp/opagent2/blk_v10.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
