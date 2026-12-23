import torch
# ◇ consolidation v4: v1 generic gated read-out block (48 neurons/layer) + key->value memory of the definition's
# copy steps (11 neurons/layer), see b1.py and b4.py
P = "/home/USER/wsp/opagent2/blk_v4.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
