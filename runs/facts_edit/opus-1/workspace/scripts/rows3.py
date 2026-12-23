# On-policy rows from r3 (student no-doc reads of E3's own trajectories + new phrasings).
# Keys: student layer-23 MLP inputs at positions predicting target tokens. Values: v = s*u - h_S, u = mean teacher final
# direction over teacher rows predicting the same (entity, variant, position-in-name) token (from lk_rows / lk_labels).
import sys, json, pickle, os, zipfile, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
from collections import Counter, defaultdict
torch.set_num_threads(80)
if not os.path.exists('r3/L22.npy'):
    NAMES = ['r3']; exec(open('conv.py').read())
m = model(); T = tok(); Ly = m.model.layers[23]; lm = m.lm_head.weight; gam = 1 + m.model.norm.weight
EOS = T.convert_tokens_to_ids('<|im_end|>')
texts = json.load(open('r3.json')); tm = json.load(open('r3_meta.json')); off, lens = offsets('r3'); H22 = H(22, 'r3')
# teacher mean directions per (entity, variant, k)
rows = pickle.load(open('lk_rows.pkl', 'rb')); lab = pickle.load(open('lk_labels.pkl', 'rb'))['lab']
Vf = np.load('lk_Vfinal.npy'); HS0 = np.load('lk_HS23.npy'); U = Vf + HS0; U /= np.sqrt((U ** 2).mean(1, keepdims=True))
acc = defaultdict(lambda: [np.zeros(1024), 0]); tok_of = {}
for i, l in enumerate(lab):
    if l is None: continue
    key = tuple(l); a = acc[key]; a[0] += U[i]; a[1] += 1; tok_of.setdefault(key, Counter())[rows[i]['tgt']] += 1
ubar = {k: (v[0] / v[1]).astype(np.float32) for k, v in acc.items()}
print('teacher (entity,variant,k) keys', len(ubar))
R = []  # dicts: ti, p, tgt, typ, key
bad = Counter()
for ti, (s, mt) in enumerate(zip(texts, tm)):
    enc = T(s, return_offsets_mapping=True); ids = enc.input_ids
    if len(ids) != lens[ti]: bad['len'] += 1; continue
    tj = [j for j, (a, b) in enumerate(enc.offset_mapping) if a >= mt['tstart'] and ids[j] != EOS]
    for k, j in enumerate(tj):
        key = (mt['gold'], mt['var'], k)
        if key not in ubar: bad['nokey'] += 1; continue
        if tok_of[key].most_common(1)[0][0] != ids[j]: bad['tokmismatch'] += 1; continue
        if k == 0:
            if mt['typ'] == 'ans': typ = ('ans', mt['kind'], mt['rel'], mt['subj'])
            elif mt['typ'] == 'cz': typ = ('cz', mt['rel'], mt['subj'])
            else: typ = ('lat', mt['kind'], mt['rel'], mt['subj'], 0)
        else: typ = ('sp',) + key
        R.append(dict(ti=ti, p=j - 1, tgt=ids[j], typ=typ, key=key, src=mt['typ'], kind=mt['kind']))
print('rows', len(R), 'skipped', bad, Counter(r['src'] for r in R))
X = np.zeros((len(R), 1024), np.float32); HS = np.zeros_like(X)
byT = defaultdict(list)
for i, r in enumerate(R): byT[r['ti']].append(i)
def batched_mixer(seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    xn = Ly.input_layernorm(x)
    pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
    mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
    out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
order = sorted(byT, key=lambda t: lens[t])
with torch.no_grad():
    for b in range(0, len(order), 32):
        tis = order[b:b + 32]
        seqs = [np.asarray(H22[off[t]:off[t + 1]], dtype=np.float32) for t in tis]
        for t, s, mx in zip(tis, seqs, batched_mixer(seqs)):
            idx = byT[t]; ps = [R[i]['p'] for i in idx]
            hm = torch.as_tensor(s[ps] + mx[ps]); x = Ly.post_attention_layernorm(hm)
            X[idx] = x.numpy(); HS[idx] = (hm + mlp_parts(23, hm)[1]).numpy()
Ub = np.stack([ubar[r['key']] for r in R]); hs = torch.as_tensor(HS); u = torch.as_tensor(Ub)
s = (hs * u).sum(1, keepdim=True) / (u * u).sum(1, keepdim=True)
s = torch.maximum(s, 0.5 * hs.norm(dim=1, keepdim=True) / u.norm(dim=1, keepdim=True))
V = (s * u - hs).numpy()
tg = torch.tensor([r['tgt'] for r in R])
def top1(h): return ((h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T).argmax(-1)
ok0 = (top1(hs) == tg).numpy(); ok1 = (top1(hs + torch.as_tensor(V)) == tg).numpy()
for src in ('ans', 'cz', 'lat'):
    for kk in ('k0', 'k>=1'):
        msk = np.array([r['src'] == src and ((r['key'][2] == 0) == (kk == 'k0')) for r in R])
        if msk.any(): print(f'{src:4s} {kk:5s} n={msk.sum():5d} student top1 {ok0[msk].mean():.3f}  with value {ok1[msk].mean():.3f}')
np.savez('lk3.npz', X=X, HS=HS, V=V); pickle.dump(R, open('lk3_rows.pkl', 'wb'))
print('saved; types', Counter(r['typ'][0] for r in R), 'distinct', len({r['typ'] for r in R}))
