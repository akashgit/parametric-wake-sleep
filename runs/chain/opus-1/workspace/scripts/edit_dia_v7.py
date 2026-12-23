import torch
# ◇ consolidation v7: v5 (generic gated read-out block on T' + copy-step memory) with one on-policy correction step
# of the memory output vectors (awake-vs-edited residual gap increments at copy steps, damped 0.5), see b5.py, b7.py
P = "/home/USER/wsp/opagent2/blk_v7.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
