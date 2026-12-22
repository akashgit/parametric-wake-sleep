import numpy as np, torch
# Detect-early/act-late relay for several answer-template sites.
#  L14: per site, 2 repurposed low-importance neurons detect the site and write a quiet "flag" direction.
#  L22: per site, 2 repurposed neurons read the flag and write the mean (with-definition minus without) residual delta.
VEC = "/home/USER/wsp/opagent/G_vectors.npz"
def edit(model):
    Z = np.load(VEC)
    for L in (14, 22):
        mlp = model.model.layers[L].mlp; dt = mlp.gate_proj.weight.dtype
        for j, n in enumerate(Z[f"L{L}_n"]):
            n = int(n)
            mlp.gate_proj.weight[n] = torch.tensor(Z[f"L{L}_gate"][j], dtype=dt)
            mlp.up_proj.weight[n] = torch.tensor(Z[f"L{L}_up"][j], dtype=dt)
            mlp.down_proj.weight[:, n] = torch.tensor(Z[f"L{L}_down"][j], dtype=dt)
