import json, numpy as np
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
d = np.load('read_r3.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read3_in.json')); info = json.load(open('read3_info.json'))
r2 = np.load('rep_dir.npy')
def label(k):
    enc = tok(texts[k], truncation=True, max_length=2048, return_offsets_mapping=True)
    ids = enc.input_ids; offs = enc.offset_mapping; t = texts[k]
    g0c = t.index('<think>\n') + len('<think>\n')
    onc = g0c + len(tok.decode(tok.encode(t[g0c:])[:info[k]['onset']])) if info[k]['kind'] == 'loop' else None
    ends = np.array([o[1] for o in offs]); maxc = ends[-1]
    recent = []; pos = g0c; out = []; n_on = 0
    for l in t[g0c:].split('\n'):
        s = l.strip(); lead = len(l) - len(l.lstrip(' *-\t')); c = pos + lead; pos += len(l) + 1
        if not s or c >= maxc: continue
        j = int(np.searchsorted(ends, c, side='right'))
        if j <= 0 or j >= len(ids): continue
        content = l.strip(' *-\t'); is_rep = content in recent[-60:]; recent.append(content)
        if not is_rep: kind = 'novel_' + info[k]['kind']
        elif onc is not None and c >= onc:
            kind = 'rep_onset' if n_on < 8 else 'rep_deep'; n_on += 1
        else: kind = 'rep_clean'
        out.append((off[k] + j - 1, kind))
    return out
rows = sum([label(k) for k in range(len(texts))], [])
idx = np.array([r[0] for r in rows]); kinds = np.array([r[1] for r in rows])
for kk in sorted(set(kinds)): print(kk, (kinds == kk).sum())
fin = np.zeros(off[-1], bool)
for k, inf in enumerate(info):
    if inf['kind'] == 'fin': fin[off[k]:off[k+1]] = True
def auc(a, b):
    v = np.concatenate([a, b]); r = v.argsort().argsort()
    return (r[:len(a)].sum() - len(a) * (len(a) - 1) / 2) / (len(a) * len(b))
prev = None
print('layer | resid proj r2: onset deep novel_fin | AUC onset-vs-novel | increment proj: onset deep novel_fin allclean_rms')
for L in range(24):
    X = d[f'L{L}'].astype(np.float32)
    s = X @ r2
    inc = s - (prev if prev is not None else 0)
    on = kinds == 'rep_onset'; dp = kinds == 'rep_deep'; nv = np.isin(kinds, ['novel_fin', 'novel_loop'])
    print(f"L{L:2d} | {s[idx[on]].mean():6.3f} {s[idx[dp]].mean():6.3f} {s[idx[kinds=='novel_fin']].mean():6.3f} | {auc(s[idx[on]], s[idx[nv]]):.3f} | {inc[idx[on]].mean():6.3f} {inc[idx[dp]].mean():6.3f} {inc[idx[kinds=='novel_fin']].mean():6.3f} {np.sqrt((inc[fin]**2).mean()):6.3f}")
    prev = s
