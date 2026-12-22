import torch
P = "/home/USER/wsp/opagent/inj1.pt"
def edit(model):
    inj = torch.load(P)
    layers = model.model.layers if hasattr(model.model, "layers") else model.model.language_model.layers
    for l, p in inj.items():
        mlp = layers[l].mlp; j = p["j"]
        dt = mlp.gate_proj.weight.dtype
        mlp.gate_proj.weight[j] = p["gate"].to(dt)
        mlp.up_proj.weight[j] = p["up"].to(dt)
        mlp.down_proj.weight[:, j] = p["down"].to(dt)
