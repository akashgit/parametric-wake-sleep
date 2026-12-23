# Layer-wise consolidation statistics.  python process.py L1,L2,...   (CPU; uses recorded residuals in r1/)
# For each teacher turn (WITH doc), build the student (no-doc) context: pristine chat prefix + teacher residuals of the turn.
# Student mixer output a^S (single layer, no doc) -> student mid state; target r = h^T_l - h^S_mid - MLP(h^S_mid):
# what the edited MLP must add so the layer lands on the teacher's state = what the mixer read from the doc tokens.
import sys, json, time, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(NTH)
layers = LAYERS
off, lens = offsets(); texts = json.load(open('r1.json')); meta = json.load(open('r1_meta.json'))
T = tok(); m = model()
W, P, byname, C = None, None, None, None
import common
W, P, byname, C = common.world()
ents = [p['name'] for p in P] + [c['name'] for c in W['world']['cities']] + W['world']['countries'] + sorted({p['prof'] for p in P})
THINK_END = T.convert_tokens_to_ids('</think>')
# ---------- per-turn position metadata ----------
turns = []
for ti, mm in enumerate(meta):
    for t in mm.get('turns', []):
        s = f"<|im_start|>user\n{t['user']}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{t['asst']}<|im_end|>"
        enc = T(s, return_offsets_mapping=True); ids = enc.input_ids; n = len(ids); assert n == t['n'], (n, t['n'])
        k = ids.index(THINK_END); p0 = k + 1; astart_char = len(s) - len(t['asst']) - len('<|im_end|>')
        w = np.ones(n, np.float32); w[:3] = 0
        crit = np.zeros(n, bool)
        if t['type'].endswith('latent'):
            crit[p0:n - 1] = True
        else:
            for e in ents:
                st = t['asst'].find(e)
                while st >= 0:
                    a, b = astart_char + st, astart_char + st + len(e)
                    for j, (x, y) in enumerate(enc.offset_mapping):
                        if x < b and y > a and j > 0: crit[j - 1] = True
                    st = t['asst'].find(e, st + 1)
            crit[n - 2] = True
        grp = 'A%d' % t['phr'] if t['type'] == 'direct_latent' else t['type']
        turns.append(dict(text=ti, start=t['start'], n=n, p0=p0, crit=crit, w=w, grp=grp, ids=ids, type=t['type']))
print('turns', len(turns), time.strftime('%X'))
# teacher correctness at critical positions of answer-only turns (recorded final-norm output -> lm_head)
L23 = H(23)
lm = m.lm_head.weight
nbad = {}
for t in turns:
    if not t['type'].endswith('latent'): t['ok'] = True; continue
    pos = np.where(t['crit'])[0]
    hs = torch.as_tensor(np.asarray(L23[off[t['text']] + t['start'] + pos], dtype=np.float32))
    pred = (hs @ lm.T).argmax(-1).numpy(); tgt = np.array(t['ids'])[pos + 1]
    t['ok'] = bool((pred == tgt).all()); t['ok0'] = bool(pred[0] == tgt[0])
    nbad.setdefault(t['grp'], [0, 0]); nbad[t['grp']][0] += t['ok']; nbad[t['grp']][1] += 1
print('teacher fully-correct answer-only turns', nbad)
prefix_text = [i for i, mm in enumerate(meta) if mm['kind'] == 'S'][0]
gen_texts = [i for i, mm in enumerate(meta) if mm['kind'].startswith('G')]
order = sorted(range(len(turns)), key=lambda i: turns[i]['n'])
def batched_mixer(l, seqs):
    """seqs: list of [n_i,1024] arrays; right-padded batch (causal => padding never affects real positions)."""
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs)
    x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    Ly = m.model.layers[l]; xn = Ly.input_layernorm(x)
    if hasattr(Ly, 'linear_attn'):
        out = Ly.linear_attn(hidden_states=xn, cache=None, attention_mask=None)
    else:
        pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1)
        cos, sin = m.model.rotary_emb(xn, pid)
        mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
        out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
def teacher_h23(ti):
    a, b = off[ti], off[ti + 1]
    prev = np.asarray(H(22)[a:b], dtype=np.float32)
    hm = prev + batched_mixer(23, [prev])[0]
    return hm + mlp_parts(23, hm)[1].numpy()
for l in layers:
    t0 = time.time()
    Hp = H(l - 1) if l > 0 else None; Hl = H(l) if l < 23 else None
    ids_all = None
    def prevseg(ti, a, b):
        if l == 0: return embed(T(texts[ti]).input_ids[a:b]).numpy()
        return np.asarray(Hp[off[ti] + a: off[ti] + b], dtype=np.float32)
    pre = prevseg(prefix_text, 0, 3)
    h23cache = {ti: teacher_h23(ti) for ti in sorted({t['text'] for t in turns})} if l == 23 else {}
    def curseg(ti, a, b):
        if l < 23: return np.asarray(Hl[off[ti] + a: off[ti] + b], dtype=np.float32)
        return h23cache[ti][a:b]
    acc = {}
    diag = {}
    keep = {'phi': [], 'r': [], 'grp': []}
    for bi in range(0, len(order), 48):
        idx = order[bi:bi + 48]
        seqs = [np.concatenate([pre, prevseg(turns[i]['text'], turns[i]['start'] + 3, turns[i]['start'] + turns[i]['n'])]) for i in idx]
        mixs = batched_mixer(l, seqs)
        for i, s, mx in zip(idx, seqs, mixs):
            t = turns[i]
            hmid = (s + mx)[3:]
            phi, mo = mlp_parts(l, hmid)
            tgt = curseg(t['text'], t['start'] + 3, t['start'] + t['n'])
            r = torch.as_tensor(tgt) - torch.as_tensor(hmid) - mo
            w = torch.as_tensor((t['w'][3:] * np.where(t['crit'][3:], 4.0, 1.0)).astype(np.float32))
            if not t['ok']: w = w * 0
            g = t['grp'] if t['grp'] in ('A3',) else 'main'
            for key in ([g] if g == 'main' else [g, 'main']):
                if key not in acc: acc[key] = [torch.zeros(3584, 3584, dtype=torch.float64), torch.zeros(1024, 3584, dtype=torch.float64), 0.0]
            pw = phi * w[:, None]
            for key in (['main'] if g == 'main' else ['main', g]):
                acc[key][0] += (pw.T @ phi).double(); acc[key][1] += (r.T @ pw).double(); acc[key][2] += float(w.sum())
            crit = t['crit'][3:]
            for name, msk in (('crit', crit), ('other', ~crit)):
                if msk.any():
                    d = diag.setdefault((t['type'], name), [0.0, 0.0, 0])
                    d[0] += float((r[msk] ** 2).sum()); d[1] += float((torch.as_tensor(tgt[msk]) ** 2).sum()); d[2] += int(msk.sum())
            if t['grp'] == 'A3' and t['ok']:
                keep['phi'].append(phi[crit].half().numpy()); keep['r'].append(r[crit].numpy()); keep['grp'].append(np.full(int(crit.sum()), i))
    # generic regularizer
    G = torch.zeros(3584, 3584, dtype=torch.float64); ng = 0
    gdiag = []
    for ti in gen_texts:
        a, b = off[ti], off[ti + 1]
        s = prevseg(ti, 0, b - a)
        hmid = s + batched_mixer(l, [s])[0]
        phi, mo = mlp_parts(l, hmid)
        G += (phi.T @ phi).double(); ng += phi.shape[0]
    np.savez(f'acc_L{l}.npz', A=acc['main'][0].float().numpy(), B=acc['main'][1].float().numpy(), nw=acc['main'][2],
             A3=acc['A3'][0].float().numpy(), B3=acc['A3'][1].float().numpy(), G=G.float().numpy(), ng=ng,
             k_phi=np.concatenate(keep['phi']), k_r=np.concatenate(keep['r']), k_grp=np.concatenate(keep['grp']))
    print(f'L{l} done {time.time() - t0:.0f}s', {f'{k[0]}/{k[1]}': (round((v[0] / v[2]) ** .5, 3), round((v[1] / v[2]) ** .5, 2)) for k, v in diag.items()}, flush=True)
