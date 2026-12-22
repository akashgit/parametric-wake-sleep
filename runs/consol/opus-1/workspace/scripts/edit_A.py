import numpy as np, torch
VEC = "/home/USER/wsp/opagent/A_vectors.npz"
LAYERS = [10]
SCALE = 1.0
def edit(model):
    Z = np.load(VEC)
    for L in LAYERS:
        mlp = model.model.layers[L].mlp
        n = int(Z[f"L{L}_n"])
        dt = mlp.gate_proj.weight.dtype
        mlp.gate_proj.weight[n] = torch.tensor(Z[f"L{L}_gate"], dtype=dt)
        mlp.up_proj.weight[n] = torch.tensor(Z[f"L{L}_up"], dtype=dt)
        mlp.down_proj.weight[:, n] = torch.tensor(SCALE * Z[f"L{L}_down"], dtype=dt)
