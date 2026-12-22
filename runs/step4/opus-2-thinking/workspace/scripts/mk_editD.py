import numpy as np, json
r1 = np.load('doubt_dir.npy'); r2 = np.load('rep_dir.npy')
D = np.load('repdirs_r4.npz')
u13 = D['L13'] / np.linalg.norm(D['L13']); u17 = D['L17'] / np.linalg.norm(D['L17'])
np.save('rep_dir13_C.npy', u13); np.save('rep_dir17_C.npy', u17)
f = lambda v: json.dumps([round(float(x), 7) for x in v])
src = '''import torch
R1 = %s   # doubt / "Wait" direction (from base model)
R2 = %s   # line-repeat direction, round 1 (from edit-A model, L11/L13)
U13 = %s  # line-repeat direction, round 2 (from edit-C model, L13)
U17 = %s  # line-repeat direction, round 2 (from edit-C model, L17)
def _t(v): v = torch.tensor(v, dtype=torch.float32); return v / v.norm()
def _abl_subspace(W, vecs):
    # remove span(vecs) from the output space of W (Gram-Schmidt for an exact projector)
    Q = []
    for v in vecs:
        v = v.clone()
        for q in Q: v -= (v @ q) * q
        Q.append(v / v.norm())
    Wf = W.data.float()
    for q in Q: Wf -= torch.outer(q, q @ Wf)
    W.data.copy_(Wf.to(W.dtype))
def edit(model):
    r1, r2, u13, u17 = _t(R1), _t(R2), _t(U13), _t(U17)
    for i, L in enumerate(model.model.layers):
        attn_out = L.self_attn.o_proj.weight if hasattr(L, "self_attn") else L.linear_attn.out_proj.weight
        a_dirs, m_dirs = [], []
        if 13 <= i <= 22: a_dirs.append(r1); m_dirs.append(r1)
        if i in (11, 15, 19): a_dirs.append(r2)
        if i in (12, 13): a_dirs.append(u13)
        if i in (15, 16, 17, 19): a_dirs.append(u17)
        if a_dirs: _abl_subspace(attn_out, a_dirs)
        if m_dirs: _abl_subspace(L.mlp.down_proj.weight, m_dirs)
''' % (f(r1), f(r2), f(u13), f(u17))
open('editD.py', 'w').write(src)
print('cos u13,r2', u13 @ r2, 'u17,r2', u17 @ r2, 'u13,u17', u13 @ u17, 'r1,u13', r1 @ u13, 'r1,u17', r1 @ u17)
