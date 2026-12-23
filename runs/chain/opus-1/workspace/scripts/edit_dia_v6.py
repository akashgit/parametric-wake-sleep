import torch
# ◇ consolidation v6: generic gated read-out block on the context-matched target T' (48 neurons/layer)
# + key->value memory of the definition's copy steps (11 neurons/layer), fitted incl. on-policy-phrased decision contexts (b6.py)
P = "/home/USER/wsp/opagent2/blk_v6.pt"
def edit(model):
    V = torch.load(P)
    layers = model.model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        js = torch.tensor(p["js"])
        mlp.gate_proj.weight[js] = p["gate"].to(dt)
        mlp.up_proj.weight[js] = p["up"].to(dt)
        mlp.down_proj.weight[:, js] = p["down"].to(dt)
