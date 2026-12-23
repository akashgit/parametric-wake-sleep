# Do student (no-doc) activations identify the fact in a phrasing-invariant way?
# Nearest-centroid (whitened) classification of phrasing-3 keys among 160 facts, centroids from phrasings 0-2.
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
torch.set_num_threads(80)
m = model(); T = tok()
TM = pickle.load(open('turnmeta.pkl', 'rb')); gturns = json.load(open('tv/turns.json'))
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
sm = json.load(open('r2a_meta.json')); soff, _ = offsets('r2a'); stx = json.load(open('r2a.json'))
rows = []
for j, x in enumerate(sm):
    g = gidx[(x['ti'], x['k'])]; tm = TM[g]
    if tm['type'] != 'direct_latent': continue
    ids = tm['ids']; subj = tm['subj']
    # subject last token: find subject span in token sequence
    sid = T(' ' + subj).input_ids if False else None
    txt = stx[j]; st = txt.find(subj); enc = T(txt, return_offsets_mapping=True)
    e = st + len(subj); slast = max(i for i, (a, b) in enumerate(enc.offset_mapping) if a < e and b > st)
    rows.append(dict(j=j, g=g, p0=tm['p0'], slast=slast, fact=(tm['rel'], subj), phr=int(tm['grp'][1])))
facts = sorted({r['fact'] for r in rows}); fid = {f: i for i, f in enumerate(facts)}
subjects = sorted({f[1] for f in facts}); sidm = {s: i for i, s in enumerate(subjects)}
print(len(rows), 'rows', len(facts), 'facts')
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
def nc_acc(X, labels, phr, nclass):
    X = X - X.mean(0, keepdims=True)
    tr = phr < 3; te = phr == 3
    # within-class whitening from training rows
    cent = np.zeros((nclass, X.shape[1])); cnt = np.zeros(nclass)
    for x, y in zip(X[tr], labels[tr]): cent[y] += x; cnt[y] += 1
    cent /= np.maximum(cnt, 1)[:, None]
    Wc = X[tr] - cent[labels[tr]]
    Cw = Wc.T @ Wc / len(Wc) + 1e-2 * np.eye(X.shape[1]) * np.trace(Wc.T @ Wc / len(Wc)) / X.shape[1]
    L = np.linalg.cholesky(np.linalg.inv(Cw))
    Xc, Cc = X[te] @ L, cent @ L
    d = ((Xc[:, None, :] - Cc[None]) ** 2).sum(-1)
    return float((d.argmin(1) == labels[te]).mean())
labels_f = np.array([fid[r['fact']] for r in rows]); labels_s = np.array([sidm[r['fact'][1]] for r in rows]); phr = np.array([r['phr'] for r in rows])
Hcache = None
for l in range(0, 24, 2) if 'ALL' not in globals() else range(24):
    prev = [np.asarray(H(l - 1, 'r2a')[soff[r['j']]:soff[r['j'] + 1]], dtype=np.float32) if l > 0 else embed(T(stx[r['j']]).input_ids).numpy() for r in rows]
    mixs = []
    for b in range(0, len(prev), 64): mixs += batched_mixer(l, prev[b:b + 64])
    Xp0 = np.stack([(p + mx)[r['p0']] for p, mx, r in zip(prev, mixs, rows)])
    Xs = np.stack([(p + mx)[r['slast']] for p, mx, r in zip(prev, mixs, rows)])
    xp0 = m.model.layers[l].post_attention_layernorm(torch.as_tensor(Xp0)).numpy()
    xs = m.model.layers[l].post_attention_layernorm(torch.as_tensor(Xs)).numpy()
    print(f'L{l:2d}  p0: fact-id acc {nc_acc(xp0, labels_f, phr, len(facts)):.3f}  subject-id acc {nc_acc(xp0, labels_s, phr, len(subjects)):.3f}   '
          f'subject-last-token: subject-id acc {nc_acc(xs, labels_s, phr, len(subjects)):.3f}', flush=True)
