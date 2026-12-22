import torch
P = "/home/USER/wsp/opagent/virt_3_7_11_15_19_23.pt"
GAIN = 1.0
def edit(model):
    V = torch.load(P)
    layers = model.model.layers if hasattr(model.model, "layers") else model.model.language_model.layers
    for l, p in V.items():
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        for n, j in enumerate(p["js"]):
            mlp.gate_proj.weight[j] = p["gate"][n].to(dt)
            mlp.up_proj.weight[j] = p["up"][n].to(dt)
            mlp.down_proj.weight[:, j] = (GAIN * p["down"][:, n]).to(dt)
