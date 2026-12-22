import torch
# cons_v4 maps with per-layer calibration gain = 1/(heldout gated cos * heldout norm ratio), from b18 output:
# makes the emulated read-out's projection onto the true (awake) read-out equal to the true magnitude.
P = "/home/USER/wsp/opagent/lr_all2.pt"
COS = [0.68,0.71,0.72,0.65,0.69,0.78,0.82,0.70,0.72,0.79,0.77,0.65,0.71,0.68,0.84,0.63,0.80,0.76,0.77,0.61,0.80,0.65,0.59,0.63]
RAT = [0.83,0.93,0.99,1.00,0.98,0.98,0.99,1.08,0.97,0.99,1.00,1.09,0.90,0.94,0.98,1.05,1.00,0.96,0.99,1.05,1.00,0.95,0.89,0.95]
def edit(model):
    V = torch.load(P)
    layers = model.model.layers if hasattr(model.model, "layers") else model.model.language_model.layers
    for l, p in V.items():
        gain = min(2.0, 1.0 / (COS[l] * RAT[l]))
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        for n, j in enumerate(p["js"]):
            mlp.gate_proj.weight[j] = p["gate"][n].to(dt)
            mlp.up_proj.weight[j] = p["up"][n].to(dt)
            mlp.down_proj.weight[:, j] = (gain * p["down"][:, n]).to(dt)
