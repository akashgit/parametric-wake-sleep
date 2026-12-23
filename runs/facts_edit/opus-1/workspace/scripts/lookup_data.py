# Collect, for given layers, student MLP inputs x at critical rows (answer-only + cot turns) and generic rows,
# plus row metadata and values (sum of teacher doc reads over layers in VSUM). Saves lk_L{l}.npz and lk_rows.pkl.
# wrapper sets: LAYERS, VSUM (list of read layers to sum for the value), NGEN
import sys, json, pickle, time, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); T = tok()
TM = pickle.load(open('turnmeta.pkl', 'rb')); gturns = json.load(open('tv/turns.json')); tpos = np.load('tv/tpos.npy')
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
SRC = {'r2a': 'r2a', 'r2b': 'r2b'}
stexts = []
for src in SRC:
    for j, x in enumerate(json.load(open(f'{src}_meta.json'))): stexts.append((src, j, gidx[(x['ti'], x['k'])]))
soff = {src: offsets(src)[0] for src in SRC}; stx = {src: json.load(open(f'{src}.json')) for src in SRC}
# rows: critical positions of ok turns
rows = []
for si, (src, j, g) in enumerate(stexts):
    tm = TM[g]
    if not tm['ok']: continue
    for p in np.where(tm['crit'])[0]:
        if tm['type'].endswith('latent'): typ = (tm['type'].split('_')[0], tm['rel'], tm['subj'], int(p - tm['p0']))
        else: typ = ('cot', g, int(p))
        rows.append(dict(si=si, g=g, p=int(p), typ=typ, grp=tm['grp'], kind=tm['type'], tgt=tm['ids'][p + 1]))
print('rows', len(rows), time.strftime('%X'))
# values: sum of teacher doc reads
V = np.zeros((len(rows), 1024), np.float32)
for l in VSUM:
    A = np.load(f'tv/L{l}.npy', mmap_mode='r')
    idx = np.array([tpos[r['g']] + r['p'] - 3 for r in rows])
    V += A[idx].astype(np.float32)
pickle.dump(rows, open('lk_rows.pkl', 'wb')); np.save('lk_V.npy', V)
meta1 = json.load(open('r1_meta.json')); off1, _ = offsets('r1')
gen_texts = [i for i, mm in enumerate(meta1) if mm['kind'].startswith('G')]
def batched_mixer(l, seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    Ly = m.model.layers[l]; xn = Ly.input_layernorm(x)
    if hasattr(Ly, 'linear_attn'): out = Ly.linear_attn(hidden_states=xn, cache=None, attention_mask=None)
    else:
        pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
        mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
        out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
rng = np.random.RandomState(0)
for l in LAYERS:
    t0 = time.time(); Ly = m.model.layers[l]
    need = sorted({r['si'] for r in rows}); X = np.zeros((len(rows), 1024), np.float32)
    byS = {}
    for i, r in enumerate(rows): byS.setdefault(r['si'], []).append(i)
    order = sorted(need, key=lambda si: TM[stexts[si][2]]['n'])
    Hs = {src: H(l - 1, src) for src in SRC}
    for b in range(0, len(order), 64):
        sis = order[b:b + 64]
        seqs = [np.asarray(Hs[stexts[si][0]][soff[stexts[si][0]][stexts[si][1]]:soff[stexts[si][0]][stexts[si][1] + 1]], dtype=np.float32) for si in sis]
        mixs = batched_mixer(l, seqs)
        for si, s, mx in zip(sis, seqs, mixs):
            hm = s + mx
            for i in byS[si]: X[i] = hm[rows[i]['p']]
    X = Ly.post_attention_layernorm(torch.as_tensor(X)).numpy()
    Hg = H(l - 1, 'r1'); G = []
    for ti in gen_texts:
        s = np.asarray(Hg[off1[ti]:off1[ti + 1]], dtype=np.float32); hm = s + batched_mixer(l, [s])[0]; G.append(hm)
    G = np.concatenate(G); G = G[rng.choice(len(G), min(NGEN, len(G)), replace=False)]
    G = Ly.post_attention_layernorm(torch.as_tensor(G)).numpy()
    # neuron importance on generic text: share of MLP output energy
    xg = torch.as_tensor(G); a = torch.nn.functional.silu(Ly.mlp.gate_proj(xg)) * Ly.mlp.up_proj(xg)
    imp = (a.pow(2).mean(0) * Ly.mlp.down_proj.weight.pow(2).sum(0)).numpy()
    np.savez(f'lk_L{l}.npz', X=X.astype(np.float16), G=G.astype(np.float16), imp=imp)
    s = np.sort(imp); print(f'L{l} {time.time() - t0:.0f}s  importance share of lowest 10%/20%/30% neurons: '
                            f'{s[:358].sum() / s.sum():.4f} {s[:717].sum() / s.sum():.4f} {s[:1075].sum() / s.sum():.4f}', flush=True)
