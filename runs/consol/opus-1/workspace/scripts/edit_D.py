import numpy as np, torch
# Detect-early/act-late relay: repurpose 4 low-importance neurons at L14 (detectors -> flag) and 4 at L22 (flag -> def delta).
VEC = "/home/USER/wsp/opagent/D_vectors.npz"
SCALE22 = 1.0
def edit(model):
    Z = np.load(VEC)
    for L, sc in [(14, 1.0), (22, SCALE22)]:
        mlp = model.model.layers[L].mlp; dt = mlp.gate_proj.weight.dtype
        for j, n in enumerate(Z[f"L{L}_n"]):
            n = int(n)
            mlp.gate_proj.weight[n] = torch.tensor(Z[f"L{L}_gate"][j], dtype=dt)
            mlp.up_proj.weight[n] = torch.tensor(Z[f"L{L}_up"][j], dtype=dt)
            mlp.down_proj.weight[:, n] = torch.tensor(sc * Z[f"L{L}_down"][j], dtype=dt)
