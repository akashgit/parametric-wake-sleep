import json, numpy as np
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
RD, INF = open('tag.txt').read().split()[:2]   # e.g. "r4 read4"
d = np.load(f'read_{RD}.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open(f'{INF}_in.json')); info = json.load(open(f'{INF}_info.json'))
r1 = np.load('doubt_dir.npy'); r2 = np.load('rep_dir.npy')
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
        out.append((off[k] + j - 1, kind, k))
    return out
rows = sum([label(k) for k in range(len(texts))], [])
idx = np.array([r[0] for r in rows]); kinds = np.array([r[1] for r in rows]); tid = np.array([r[2] for r in rows])
for kk in sorted(set(kinds)): print(kk, (kinds == kk).sum())
fin = np.zeros(off[-1], bool)
for k, inf in enumerate(info):
    if inf['kind'] == 'fin': fin[off[k]:off[k+1]] = True
def auc(a, b):
    v = np.concatenate([a, b]); r = v.argsort().argsort()
    return (r[:len(a)].sum() - len(a) * (len(a) - 1) / 2) / (len(a) * len(b))
on = kinds == 'rep_onset'; dp = kinds == 'rep_deep'; nv = np.isin(kinds, ['novel_fin', 'novel_loop']); pos = on | dp
tr = (np.random.default_rng(0).random(len(texts)) < 0.5)[tid]
dirs = {}
for L in range(24):
    X = d[f'L{L}'].astype(np.float32)
    diff = X[idx[pos & tr]].mean(0) - X[idx[nv & tr]].mean(0); dirs[L] = diff
    u = diff / np.linalg.norm(diff); s = X[idx] @ u
    print(f"L{L:2d} new-dir |diff|={np.linalg.norm(diff):.2f} heldout AUC onset={auc(s[on & ~tr], s[nv & ~tr]):.3f} deep={auc(s[dp & ~tr], s[nv & ~tr]):.3f} cos(r2)={u @ r2:.3f}")
np.savez(f'repdirs_{RD}.npz', **{f'L{L}': v for L, v in dirs.items()})
# attribution with a mid-layer new direction
for ref in [13, 17]:
    u = dirs[ref] / np.linalg.norm(dirs[ref])
    print(f'--- increments of projection on new L{ref} direction: onset deep novel_fin | clean rms')
    prev = 0
    for L in range(24):
        s = d[f'L{L}'].astype(np.float32) @ u; inc = s - prev; prev = s
        print(f"L{L:2d} {inc[idx[on]].mean():7.3f} {inc[idx[dp]].mean():7.3f} {inc[idx[kinds=='novel_fin']].mean():7.3f} | {np.sqrt((inc[fin]**2).mean()):.3f}")
