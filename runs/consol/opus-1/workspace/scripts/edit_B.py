import numpy as np, torch
# Each entry: (vector file, site names, scale)
SPECS = [("/home/USER/wsp/opagent/B14_vectors.npz", ["S1", "S2"], 1.0)]
def edit(model):
    for path, sites, scale in SPECS:
        Z = np.load(path); L = int(Z["layer"])
        mlp = model.model.layers[L].mlp; dt = mlp.gate_proj.weight.dtype
        for s in sites:
            for j, n in enumerate(Z[f"{s}_n"]):
                n = int(n)
                mlp.gate_proj.weight[n] = torch.tensor(Z[f"{s}_gate"][j], dtype=dt)
                mlp.up_proj.weight[n] = torch.tensor(Z[f"{s}_up"][j], dtype=dt)
                mlp.down_proj.weight[:, n] = torch.tensor(scale * Z[f"{s}_down"], dtype=dt)
