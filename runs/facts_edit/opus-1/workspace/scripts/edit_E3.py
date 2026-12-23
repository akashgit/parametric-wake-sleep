import numpy as np, torch
def edit(model):
    z = np.load('/home/USER/wsp/kagent/lk23_E3.npz')
    mlp = model.model.layers[23].mlp
    for name, key in (('gate_proj', 'gate'), ('up_proj', 'up'), ('down_proj', 'down')):
        W = getattr(mlp, name).weight
        W.copy_(torch.as_tensor(z[key], dtype=torch.float32).to(W.dtype))
