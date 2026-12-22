import json, numpy as np
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
d = np.load('read_r2.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read2_in.json')); info = json.load(open('read2_info.json'))
LAY = [11, 13, 15, 17, 19, 21, 23]
r1 = np.load('doubt_dir.npy')
rows = []  # (global_idx, label, kind) kind: 'novel','rep_onset','rep_deep','rep_clean'
for k in range(len(texts)):
    enc = tok(texts[k], truncation=True, max_length=2048, return_offsets_mapping=True)
    ids = enc.input_ids; offs = enc.offset_mapping; t = texts[k]
    g0c = t.index('<think>\n') + len('<think>\n')
    onc = g0c + len(tok.decode(tok.encode(t[g0c:])[:info[k]['onset']])) if info[k]['kind'] == 'loop' else None
    # line table
    recent = []
    line_start_char = g0c
    # iterate lines of the generation in char space
    gen = t[g0c:]
    pos = g0c
    lines = gen.split('\n')
    # map char -> token idx
    starts = np.array([o[0] for o in offs]); ends = np.array([o[1] for o in offs])
    maxc = ends[-1]
    n_onset = 0
    for li, l in enumerate(lines):
        s = l.strip()
        lead = len(l) - len(l.lstrip(' *-\t'))
        c = pos + lead  # char of first content
        pos += len(l) + 1
        if not s or c >= maxc:
            continue
        j = int(np.searchsorted(ends, c, side='right'))  # token containing char c
        if j <= 0 or j >= len(ids): continue
        content = l.strip(' *-\t')
        is_rep = content in recent[-60:]
        recent.append(content)
        if not is_rep: kind = 'novel'
        elif onc is not None and c >= onc:
            kind = 'rep_onset' if n_onset < 8 else 'rep_deep'; n_onset += 1
        else: kind = 'rep_clean'
        rows.append((off[k] + j - 1, kind, k))
kinds = np.array([r[1] for r in rows]); idx = np.array([r[0] for r in rows]); tid = np.array([r[2] for r in rows])
for kk in ['novel', 'rep_onset', 'rep_deep', 'rep_clean']: print(kk, (kinds == kk).sum())
rng = np.random.default_rng(0)
train_text = rng.random(len(texts)) < 0.5
tr = train_text[tid]
pos = np.isin(kinds, ['rep_onset', 'rep_deep'])
neg = kinds == 'novel'
def auc(a, b):
    v = np.concatenate([a, b]); r = v.argsort().argsort()
    return (r[:len(a)].sum() - len(a) * (len(a) - 1) / 2) / (len(a) * len(b))
dirs = {}
for L in LAY:
    X = d[f'L{L}'].astype(np.float32)
    diff = X[idx[pos & tr]].mean(0) - X[idx[neg & tr]].mean(0)
    u = diff / np.linalg.norm(diff)
    s = X[idx] @ u
    te = ~tr
    print(f"L{L} |diff|={np.linalg.norm(diff):.2f} AUC onset={auc(s[(kinds=='rep_onset')&te], s[neg&te]):.3f} deep={auc(s[(kinds=='rep_deep')&te], s[neg&te]):.3f} clean_rep={auc(s[(kinds=='rep_clean')&te], s[neg&te]):.3f} cos(r1)={u@r1:.3f}")
    dirs[f'L{L}'] = diff
    # onset-specific direction
    diff_o = X[idx[(kinds == 'rep_onset') & tr]].mean(0) - X[idx[neg & tr]].mean(0)
    uo = diff_o / np.linalg.norm(diff_o); so = X[idx] @ uo
    print(f"     onset-dir AUC onset={auc(so[(kinds=='rep_onset')&te], so[neg&te]):.3f} cos(u,uo)={u@uo:.3f}")
    dirs[f'O{L}'] = diff_o
np.savez('rep_dirs.npz', **dirs)
ks = [f'L{L}' for L in LAY]
M = np.array([dirs[k] / np.linalg.norm(dirs[k]) for k in ks]); print(np.round(M @ M.T, 2))
