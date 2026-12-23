# Final-state values for layer-23 writes: v = s*u_T - h^S_23, with u_T the teacher's final normalized direction
# (recorded post-norm L23 divided by norm weight) and s the least-squares scale onto the student's own h^S_23.
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); T = tok(); gam = 1 + m.model.norm.weight
rows = pickle.load(open('lk_rows.pkl', 'rb'))
TM = pickle.load(open('turnmeta.pkl', 'rb')); gturns = json.load(open('tv/turns.json'))
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
SRC = ['r2a', 'r2b']; stexts = []
for src in SRC:
    for j, x in enumerate(json.load(open(f'{src}_meta.json'))): stexts.append((src, j, gidx[(x['ti'], x['k'])]))
soff = {src: offsets(src)[0] for src in SRC}; off1, _ = offsets('r1')
def batched_mixer(l, seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    Ly = m.model.layers[l]; xn = Ly.input_layernorm(x)
    pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
    mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
    out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
byS = {}
for i, r in enumerate(rows): byS.setdefault(r['si'], []).append(i)
HS = np.zeros((len(rows), 1024), np.float32); UT = np.zeros((len(rows), 1024), np.float32)
H22 = {src: H(22, src) for src in SRC}; L23T = H(23, 'r1')
order = sorted(byS, key=lambda si: TM[stexts[si][2]]['n'])
for b in range(0, len(order), 64):
    sis = order[b:b + 64]
    seqs = [np.asarray(H22[stexts[si][0]][soff[stexts[si][0]][stexts[si][1]]:soff[stexts[si][0]][stexts[si][1] + 1]], dtype=np.float32) for si in sis]
    mixs = batched_mixer(23, seqs)
    for si, s, mx in zip(sis, seqs, mixs):
        hm = s + mx; idx = byS[si]; ps = [rows[i]['p'] for i in idx]
        h = torch.as_tensor(hm[ps]); h = h + mlp_parts(23, h)[1]
        HS[idx] = h.numpy()
        g = stexts[si][2]; ti, k, st, n = gturns[g]
        UT[idx] = np.asarray(L23T[[off1[ti] + st + p for p in ps]], dtype=np.float32) / gam.numpy()
hs = torch.as_tensor(HS); u = torch.as_tensor(UT)
s = (hs * u).sum(1, keepdim=True) / (u * u).sum(1, keepdim=True)
Vf = (s * u - hs).numpy()
np.save('lk_Vfinal.npy', Vf); np.save('lk_HS23.npy', HS)
lm = m.lm_head.weight
tg = torch.tensor([r['tgt'] for r in rows])
chk = torch.as_tensor(Vf[:2000]) + hs[:2000]
lg = (chk / chk.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T
print('teacher-final replay top1 on first 2000 rows:', float((lg.argmax(-1) == tg[:2000]).float().mean()),
      '|Vf| mean', float(np.linalg.norm(Vf, axis=1).mean()), '|hS23|', float(hs.norm(dim=1).mean()))
