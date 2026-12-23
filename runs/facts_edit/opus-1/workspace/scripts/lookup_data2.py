# Extra rows: first NSTYLE response positions of CoT turns (p0..p0+NSTYLE-1) -> L23 MLP inputs, h^S_23, final-state values.
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); T = tok(); gam = 1 + m.model.norm.weight; Ly = m.model.layers[23]
TM = pickle.load(open('turnmeta.pkl', 'rb')); gturns = json.load(open('tv/turns.json'))
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
SRC = ['r2a', 'r2b']; stexts = []
for src in SRC:
    for j, x in enumerate(json.load(open(f'{src}_meta.json'))): stexts.append((src, j, gidx[(x['ti'], x['k'])]))
soff = {src: offsets(src)[0] for src in SRC}; off1, _ = offsets('r1')
NSTYLE = globals().get('NSTYLE', 16); OUT = globals().get('OUT', 'lk_style')
rows = []
for si, (src, j, g) in enumerate(stexts):
    tm = TM[g]
    if tm['type'].endswith('cot'):
        for k in range(NSTYLE):
            p = tm['p0'] + k
            if p < tm['n'] - 1: rows.append(dict(si=si, g=g, p=p, typ=('style', tm['type'].split('_')[0], tm['rel'], k), grp=tm['grp'], kind=tm['type'], tgt=tm['ids'][p + 1]))
print('style rows', len(rows))
def batched_mixer(l, seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    xn = Ly.input_layernorm(x)
    pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
    mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
    out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
byS = {}
for i, r in enumerate(rows): byS.setdefault(r['si'], []).append(i)
X = np.zeros((len(rows), 1024), np.float32); HS = np.zeros_like(X); UT = np.zeros_like(X)
H22 = {src: H(22, src) for src in SRC}; L23T = H(23, 'r1')
order = sorted(byS, key=lambda si: TM[stexts[si][2]]['n'])
for b in range(0, len(order), 64):
    sis = order[b:b + 64]
    seqs = [np.asarray(H22[stexts[si][0]][soff[stexts[si][0]][stexts[si][1]]:soff[stexts[si][0]][stexts[si][1] + 1]], dtype=np.float32) for si in sis]
    mixs = batched_mixer(23, seqs)
    for si, s, mx in zip(sis, seqs, mixs):
        hm = torch.as_tensor(s + mx); idx = byS[si]; ps = [rows[i]['p'] for i in idx]
        x = Ly.post_attention_layernorm(hm[ps]); h = hm[ps] + mlp_parts(23, hm[ps])[1]
        X[idx] = x.numpy(); HS[idx] = h.numpy()
        ti, k, st, n = gturns[stexts[si][2]]
        UT[idx] = np.asarray(L23T[[off1[ti] + st + p for p in ps]], dtype=np.float32) / gam.numpy()
hs = torch.as_tensor(HS); u = torch.as_tensor(UT); s = (hs * u).sum(1, keepdim=True) / (u * u).sum(1, keepdim=True)
np.savez(f'{OUT}.npz', X=X, HS=HS, V=(s * u - hs).numpy()); pickle.dump(rows, open(f'{OUT}_rows.pkl', 'wb'))
print('saved')
