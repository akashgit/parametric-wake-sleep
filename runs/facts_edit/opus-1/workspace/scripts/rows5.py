# Rows from r5 (value rows: ans/cz/lat; zero rows: nd/zp0/body) and body zero rows from r3.
import sys, json, pickle, os, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
from collections import Counter, defaultdict
torch.set_num_threads(80)
RUN = globals().get('RUN', 'r5')
if not os.path.exists(f'{RUN}/L22.npy'):
    NAMES = [RUN]; exec(open('conv.py').read())
m = model(); T = tok(); Ly = m.model.layers[23]; lm = m.lm_head.weight; gam = 1 + m.model.norm.weight
EOS = T.convert_tokens_to_ids('<|im_end|>'); THK = T.convert_tokens_to_ids('</think>')
rows = pickle.load(open('lk_rows.pkl', 'rb')); lab = pickle.load(open('lk_labels.pkl', 'rb'))['lab']
Vf = np.load('lk_Vfinal.npy'); HS0 = np.load('lk_HS23.npy'); U = Vf + HS0; U /= np.sqrt((U ** 2).mean(1, keepdims=True))
acc = defaultdict(lambda: [np.zeros(1024), 0]); tok_of = {}
for i, l in enumerate(lab):
    if l is None: continue
    key = tuple(l); a = acc[key]; a[0] += U[i]; a[1] += 1; tok_of.setdefault(key, Counter())[rows[i]['tgt']] += 1
ubar = {k: (v[0] / v[1]).astype(np.float32) for k, v in acc.items()}
def batched_mixer(seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    xn = Ly.input_layernorm(x)
    pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
    mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
    out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
def compute(rd, R):
    """X (MLP input) and HS (state after layer 23, old MLP) at rows R (dicts with ti, p)."""
    off, lens = offsets(rd); H22 = H(22, rd); X = np.zeros((len(R), 1024), np.float32); HS = np.zeros_like(X)
    byT = defaultdict(list)
    for i, r in enumerate(R): byT[r['ti']].append(i)
    order = sorted(byT, key=lambda t: lens[t])
    with torch.no_grad():
        for b in range(0, len(order), 16):
            tis = order[b:b + 16]
            seqs = [np.asarray(H22[off[t]:off[t + 1]], dtype=np.float32) for t in tis]
            for t, s, mx in zip(tis, seqs, batched_mixer(seqs)):
                idx = byT[t]; ps = [R[i]['p'] for i in idx]
                hm = torch.as_tensor(s[ps] + mx[ps]); X[idx] = Ly.post_attention_layernorm(hm).numpy(); HS[idx] = (hm + mlp_parts(23, hm)[1]).numpy()
    return X, HS
rng = np.random.RandomState(0)
def build_rows(rd, texts, tm, want_values=True):
    off, lens = offsets(rd); RV, RZ = [], []; bad = Counter()
    for ti, (s, mt) in enumerate(zip(texts, tm)):
        enc = T(s, return_offsets_mapping=True); ids = enc.input_ids; om = enc.offset_mapping
        if len(ids) != lens[ti]: bad['len'] += 1; continue
        if mt['typ'] in ('ans', 'cz', 'lat') and want_values:
            tj = [j for j, (a, b) in enumerate(om) if a >= mt['tstart'] and ids[j] != EOS]
            for k, j in enumerate(tj):
                key = (mt['gold'], mt['var'], k)
                if key not in ubar: bad['nokey'] += 1; continue
                if tok_of[key].most_common(1)[0][0] != ids[j]: bad['tokmis'] += 1; continue
                if k == 0:
                    typ = ('ans', mt['kind'], mt['rel'], mt['subj']) if mt['typ'] == 'ans' else ('cz', mt['rel'], mt['subj']) if mt['typ'] == 'cz' else ('lat', mt['kind'], mt['rel'], mt['subj'], 0)
                else: typ = ('sp',) + key
                RV.append(dict(ti=ti, p=j - 1, tgt=ids[j], typ=typ, key=key, src=mt['typ'], kind=mt['kind']))
        if mt['typ'] == 'ans':   # body rows of the model's own reasoning -> zero rows
            p0 = ids.index(THK) + 1; a_tok = next(j for j, (a, b) in enumerate(om) if b > mt['tstart'] - 7)
            cand = list(range(p0 + 16, a_tok - 1))
            for p in rng.permutation(cand)[:40]: RZ.append(dict(ti=ti, p=int(p), tgt=ids[p + 1], src='body'))
        if mt['typ'] == 'nd':
            for t in mt['turns']:
                tj = [j for j, (a, b) in enumerate(om) if a >= t['tstart']]
                j0 = tj[0]; j1 = next(j for j in tj if ids[j] == EOS)
                for j in range(j0, j1 + 1): RZ.append(dict(ti=ti, p=j - 1, tgt=ids[j], src='nd', k=j - j0))
            RZ.append(dict(ti=ti, p=len(ids) - 1, tgt=-1, src='ndp0'))
        if mt['typ'] == 'zp0': RZ.append(dict(ti=ti, p=len(ids) - 1, tgt=-1, src='zp0'))
        if mt['typ'] == 'loop':   # looping trajectories: body positions -> zero rows
            p0 = ids.index(THK) + 1
            for p in rng.permutation(list(range(p0 + 16, len(ids) - 1)))[:60]: RZ.append(dict(ti=ti, p=int(p), tgt=ids[p + 1], src='loop'))
    print(rd, 'value rows', len(RV), Counter(r['src'] for r in RV), 'zero rows', len(RZ), Counter(r['src'] for r in RZ), 'bad', bad)
    return RV, RZ
if RUN == 'r6':
    RV6, RZ6 = build_rows('r6', json.load(open('r6.json')), json.load(open('r6_meta.json')))
    XV, HV = compute('r6', RV6)
    Ub = np.stack([ubar[r['key']] for r in RV6]); hs = torch.as_tensor(HV); u = torch.as_tensor(Ub)
    s = (hs * u).sum(1, keepdim=True) / (u * u).sum(1, keepdim=True); s = torch.maximum(s, 0.5 * hs.norm(dim=1, keepdim=True) / u.norm(dim=1, keepdim=True))
    XZ6, HZ6 = compute('r6', RZ6)
    np.savez('lk6.npz', X=XV, HS=HV, V=(s * u - hs).numpy()); pickle.dump(RV6, open('lk6_rows.pkl', 'wb'))
    np.savez('lk6_zero.npz', X=XZ6, HS=HZ6); pickle.dump(RZ6, open('lk6_zero_rows.pkl', 'wb'))
    print('saved r6'); raise SystemExit
RV5, RZ5 = build_rows('r5', json.load(open('r5.json')), json.load(open('r5_meta.json')))
_, RZ3 = build_rows('r3', json.load(open('r3.json')), [dict(mt, typ=('ans' if mt['typ'] == 'ans' else 'skip')) for mt in json.load(open('r3_meta.json'))], want_values=False)
XV, HV = compute('r5', RV5)
Ub = np.stack([ubar[r['key']] for r in RV5]); hs = torch.as_tensor(HV); u = torch.as_tensor(Ub)
s = (hs * u).sum(1, keepdim=True) / (u * u).sum(1, keepdim=True); s = torch.maximum(s, 0.5 * hs.norm(dim=1, keepdim=True) / u.norm(dim=1, keepdim=True))
V = (s * u - hs).numpy()
XZ5, HZ5 = compute('r5', RZ5); XZ3, HZ3 = compute('r3', RZ3)
for r in RZ3: r['src'] = 'body3'
np.savez('lk5.npz', X=XV, HS=HV, V=V); pickle.dump(RV5, open('lk5_rows.pkl', 'wb'))
np.savez('lk5_zero.npz', X=np.concatenate([XZ5, XZ3]), HS=np.concatenate([HZ5, HZ3])); pickle.dump(RZ5 + RZ3, open('lk5_zero_rows.pkl', 'wb'))
def top1(h): return ((h / h.pow(2).mean(-1, keepdim=True).sqrt() * gam) @ lm.T).argmax(-1)
tz = torch.tensor([r['tgt'] for r in RZ5]); nd = np.array([r['src'] == 'nd' for r in RZ5])
print('base teacher-forced new-doc answer-token acc', float((top1(torch.as_tensor(HZ5[nd])) == tz[nd]).float().mean()))
print('saved')
