# Edit E2: layer-23 MLP lookup memory. Repurposed neurons: gate/up rows = whitened fact-centroid keys (closed form),
# down columns = ridge-solved values (teacher with-doc final state minus student no-doc final state);
# kept neurons' down_proj refit (ridge) on generic text to compensate. All computed by build_lk23.py.
import numpy as np, torch
def edit(model):
    z = np.load('/home/USER/wsp/kagent/lk23_E2.npz')
    mlp = model.model.layers[23].mlp
    for name, key in (('gate_proj', 'gate'), ('up_proj', 'up'), ('down_proj', 'down')):
        W = getattr(mlp, name).weight
        W.copy_(torch.as_tensor(z[key], dtype=torch.float32).to(W.dtype))
