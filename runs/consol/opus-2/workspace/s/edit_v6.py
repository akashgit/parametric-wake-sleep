import torch
# Refit maps (base + cons_v3 + cons_v5 activations as inputs, same awake targets), with the same
# calibration rule as cons_v5: gain_l = 1/(held-out gated cos * held-out norm ratio), capped at 2.
P = "/home/USER/wsp/opagent/lr_all3.pt"
COS = [0.68,0.71,0.71,0.65,0.70,0.77,0.83,0.71,0.73,0.79,0.78,0.66,0.72,0.69,0.86,0.64,0.82,0.77,0.78,0.61,0.81,0.66,0.61,0.64]
RAT = [0.82,0.94,0.94,0.97,0.96,1.00,1.03,1.09,0.98,1.00,0.99,1.06,0.90,0.94,0.98,1.03,0.99,0.96,1.01,1.05,1.04,0.96,0.93,0.99]
def edit(model):
    V = torch.load(P)
    layers = model.model.layers if hasattr(model.model, "layers") else model.model.language_model.layers
    for l, p in V.items():
        gain = min(2.0, 1.0 / (COS[l] * RAT[l])) / p["gain"]   # lr_all3 already has the projection gain folded in
        mlp = layers[l].mlp; dt = mlp.gate_proj.weight.dtype
        for n, j in enumerate(p["js"]):
            mlp.gate_proj.weight[j] = p["gate"][n].to(dt)
            mlp.up_proj.weight[j] = p["up"][n].to(dt)
            mlp.down_proj.weight[:, j] = (gain * p["down"][:, n]).to(dt)
