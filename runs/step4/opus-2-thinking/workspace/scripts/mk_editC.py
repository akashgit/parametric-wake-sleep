import numpy as np, json
r1 = np.load('doubt_dir.npy'); r2 = np.load('rep_dir.npy')
src = '''import torch
R1 = %s
R2 = %s
REP_ATTN_LAYERS = [11, 15, 19]
def _abl(W, r):
    Wf = W.data.float()
    Wf -= torch.outer(r, r @ Wf)
    W.data.copy_(Wf.to(W.dtype))
def edit(model):
    r1 = torch.tensor(R1, dtype=torch.float32); r1 /= r1.norm()
    r2 = torch.tensor(R2, dtype=torch.float32); r2 -= (r2 @ r1) * r1; r2 /= r2.norm()
    for i, L in enumerate(model.model.layers):
        attn_out = L.self_attn.o_proj.weight if hasattr(L, "self_attn") else L.linear_attn.out_proj.weight
        if 13 <= i <= 22:            # doubt / "Wait" reflection direction
            _abl(L.mlp.down_proj.weight, r1); _abl(attn_out, r1)
        if i in REP_ATTN_LAYERS:     # line-repetition signal written by full-attention (induction) layers
            _abl(attn_out, r2)
''' % (json.dumps([round(float(x), 7) for x in r1]), json.dumps([round(float(x), 7) for x in r2]))
open('editC.py', 'w').write(src)
