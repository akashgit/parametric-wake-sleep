# Accumulate ridge statistics: keys = STUDENT (no-doc) MLP features at each layer, values = teacher doc reads (tv/L{l}.npy).
# wrapper sets: LAYERS, SRC (dict: read-dir prefix for student texts, e.g. {'r2a':'r2a','r2b':'r2b'}), OUT (prefix), NTH
import sys, json, time, os, pickle, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, '.')
from lib import *
import common
torch.set_num_threads(NTH)
m = model(); T = tok()
W, P, byname, C = common.world()
ents = [p['name'] for p in P] + [c['name'] for c in W['world']['cities']] + W['world']['countries'] + sorted({p['prof'] for p in P})
THINK_END = T.convert_tokens_to_ids('</think>')
gturns = json.load(open('tv/turns.json')); tpos = np.load('tv/tpos.npy')
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
meta1 = json.load(open('r1_meta.json')); off1, lens1 = offsets('r1')
# ---------- turn metadata (crit positions, p0, teacher ok) ----------
if os.path.exists('turnmeta.pkl'):
    TM = pickle.load(open('turnmeta.pkl', 'rb'))
else:
    TM = {}; lm = m.lm_head.weight; L23 = H(23, 'r1')
    for g, (ti, k, s0, n0) in enumerate(gturns):
        t = meta1[ti]['turns'][k]
        s = f"<|im_start|>user\n{t['user']}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{t['asst']}<|im_end|>"
        enc = T(s, return_offsets_mapping=True); ids = enc.input_ids; n = len(ids)
        p0 = ids.index(THINK_END) + 1; ac = len(s) - len(t['asst']) - len('<|im_end|>')
        crit = np.zeros(n, bool)
        if t['type'].endswith('latent'): crit[p0:n - 1] = True
        else:
            for e in ents:
                st = t['asst'].find(e)
                while st >= 0:
                    a, b = ac + st, ac + st + len(e)
                    for j, (x, y) in enumerate(enc.offset_mapping):
                        if x < b and y > a and j > 0: crit[j - 1] = True
                    st = t['asst'].find(e, st + 1)
            crit[n - 2] = True
        ok = True
        if t['type'].endswith('latent'):
            pos = np.where(crit)[0]
            hs = torch.as_tensor(np.asarray(L23[off1[ti] + s0 + pos], dtype=np.float32))
            ok = bool(((hs @ lm.T).argmax(-1).numpy() == np.array(ids)[pos + 1]).all())
        grp = 'A%d' % t['phr'] if t['type'] == 'direct_latent' else t['type']
        TM[g] = dict(n=n, p0=p0, crit=crit, ok=ok, grp=grp, type=t['type'], ids=ids, rel=t.get('rel'), subj=t.get('subj'), ans=t.get('ans'))
    pickle.dump(TM, open('turnmeta.pkl', 'wb'))
# ---------- student texts ----------
stexts = []  # (src, j, g)
for src in SRC:
    sm = json.load(open(f'{src}_meta.json'))
    for j, x in enumerate(sm): stexts.append((src, j, gidx[(x['ti'], x['k'])]))
soff = {src: offsets(SRC[src]) for src in SRC}
stx = {src: json.load(open(f'{src}.json')) for src in SRC}
order = sorted(range(len(stexts)), key=lambda i: TM[stexts[i][2]]['n'])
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
for l in LAYERS:
    t0 = time.time()
    V = np.load(f'tv/L{l}.npy', mmap_mode='r')
    Hs = {src: (H(l - 1, SRC[src]) if l > 0 else None) for src in SRC}
    def sprev(src, j):
        o, _ = soff[src]
        if l == 0: return embed(T(stx[src][j]).input_ids).numpy()
        return np.asarray(Hs[src][o[j]:o[j + 1]], dtype=np.float32)
    acc = {k: [torch.zeros(3584, 3584, dtype=torch.float64), torch.zeros(1024, 3584, dtype=torch.float64), 0.0] for k in ('main', 'A3')}
    keep = {'phi': [], 'v': [], 'g': []}; p0keep = {'phi': [], 'g': [], 'h23': []}
    diag = {}
    for bi in range(0, len(order), 64):
        idx = order[bi:bi + 64]
        seqs = [sprev(stexts[i][0], stexts[i][1]) for i in idx]
        mixs = batched_mixer(l, seqs)
        for i, s, mx in zip(idx, seqs, mixs):
            src, j, g = stexts[i]; tm = TM[g]
            assert s.shape[0] == tm['n'], (s.shape, tm['n'])
            hmid = (s + mx)[3:]
            phi, mo = mlp_parts(l, hmid)
            v = torch.as_tensor(np.asarray(V[tpos[g]:tpos[g + 1]], dtype=np.float32))
            crit = tm['crit'][3:]
            w = torch.as_tensor(np.where(crit, 4.0, 1.0).astype(np.float32)) * (1.0 if tm['ok'] else 0.0)
            pw = phi * w[:, None]
            keys = ['main'] + (['A3'] if tm['grp'] == 'A3' else [])
            for kk in keys:
                acc[kk][0] += (pw.T @ phi).double(); acc[kk][1] += (v.T @ pw).double(); acc[kk][2] += float(w.sum())
            for name, msk in (('crit', crit), ('other', ~crit)):
                if msk.any():
                    d = diag.setdefault((tm['type'], name), [0.0, 0.0, 0]); d[0] += float((v[msk] ** 2).sum()); d[1] += float((torch.as_tensor(s[3:][msk]) ** 2).sum()); d[2] += int(msk.sum())
            if tm['grp'] == 'A3' and tm['ok']:
                keep['phi'].append(phi[crit].half().numpy()); keep['v'].append(v[crit].numpy()); keep['g'].append(np.full(int(crit.sum()), g))
                p0keep['phi'].append(phi[tm['p0'] - 3].numpy()); p0keep['g'].append(g)
                if l == 23: p0keep['h23'].append((torch.as_tensor(hmid[tm['p0'] - 3]) + mo[tm['p0'] - 3]).numpy())
    z = np.load(f'acc_L{l}.npz')
    np.savez(f'{OUT}_L{l}.npz', A=acc['main'][0].float().numpy(), B=acc['main'][1].float().numpy(), nw=acc['main'][2],
             A3=acc['A3'][0].float().numpy(), B3=acc['A3'][1].float().numpy(), G=z['G'], ng=z['ng'],
             k_phi=np.concatenate(keep['phi']), k_r=np.concatenate(keep['v']), k_grp=np.concatenate(keep['g']),
             p0_phi=np.stack(p0keep['phi']), p0_g=np.array(p0keep['g']), p0_h23=(np.stack(p0keep['h23']) if l == 23 else np.zeros(1)))
    print(f'L{l} {time.time() - t0:.0f}s', {f'{k[0]}/{k[1]}': (round((d[0] / d[2]) ** .5, 3), round((d[1] / d[2]) ** .5, 2)) for k, d in diag.items()}, flush=True)
