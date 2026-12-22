import numpy as np, json
D = np.load('rep_dirs.npz')
r1 = np.load('doubt_dir.npy')
us = [D[k] / np.linalg.norm(D[k]) for k in ['L11', 'L13']]
r2 = np.mean(us, 0); r2 -= (r2 @ r1) * r1; r2 /= np.linalg.norm(r2)
np.save('rep_dir.npy', r2)
for k in ['L11', 'L13', 'L15', 'L17', 'L19', 'L21', 'L23']:
    print(k, round(float(r2 @ D[k] / np.linalg.norm(D[k])), 3))
print('cos r1 r2', float(r1 @ r2))
src = '''import torch
R1 = %s
R2 = %s
def _abl(W, r):
    Wf = W.data.float()
    Wf -= torch.outer(r, r @ Wf)
    W.data.copy_(Wf.to(W.dtype))
def edit(model):
    r1 = torch.tensor(R1, dtype=torch.float32); r1 /= r1.norm()
    r2 = torch.tensor(R2, dtype=torch.float32); r2 -= (r2 @ r1) * r1; r2 /= r2.norm()
    for i, L in enumerate(model.model.layers):
        mats = [L.mlp.down_proj.weight, L.self_attn.o_proj.weight if hasattr(L, "self_attn") else L.linear_attn.out_proj.weight]
        for W in mats:
            if 13 <= i <= 22: _abl(W, r1)   # doubt / "Wait" reflection direction
            if i <= 22: _abl(W, r2)         # line-repetition (loop) direction
''' % (json.dumps([round(float(x), 7) for x in r1]), json.dumps([round(float(x), 7) for x in r2]))
open('editB.py', 'w').write(src)
