import numpy as np, json
D = np.load('wait_dirs.npz')
us = [D[k] / np.linalg.norm(D[k]) for k in ['L15', 'L17', 'L19', 'L21']]
r = np.mean(us, 0); r /= np.linalg.norm(r)
for k in ['L15', 'L17', 'L19', 'L21', 'L23']:
    print(k, round(float(r @ D[k] / np.linalg.norm(D[k])), 3))
np.save('doubt_dir.npy', r)
src = '''import torch
R = %s
LAYERS = list(range(13, 23))
ALPHA = 1.0
def edit(model):
    r = torch.tensor(R, dtype=torch.float32)
    r = r / r.norm()
    layers = model.model.layers
    for i in LAYERS:
        L = layers[i]
        mats = [L.mlp.down_proj.weight]
        mats.append(L.self_attn.o_proj.weight if hasattr(L, "self_attn") else L.linear_attn.out_proj.weight)
        for W in mats:
            Wf = W.data.float()
            Wf -= ALPHA * torch.outer(r, r @ Wf)
            W.data.copy_(Wf.to(W.dtype))
''' % json.dumps([round(float(x), 7) for x in r])
open('editA.py', 'w').write(src)
print('written', len(src))
