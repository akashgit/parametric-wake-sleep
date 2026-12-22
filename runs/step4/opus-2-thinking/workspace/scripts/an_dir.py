import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
d = np.load('read_r1.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read1_in.json')); info = json.load(open('read1_info.json'))
LAY = [3, 7, 11, 15, 17, 19, 21, 23]
WAIT = {13784, 13428}
pos_idx, neg_idx, grp = [], [], []
for k in range(len(texts)):
    enc = tok(texts[k], truncation=True, max_length=2048, return_offsets_mapping=True)
    ids = enc.input_ids
    g0 = len(tok(texts[k].split('<think>\n')[0] + '<think>\n').input_ids)
    toks = [tok.decode([t]) for t in ids]
    # first "word" token of each line: previous tokens since newline are whitespace/bullets only
    since_nl = True
    for j in range(len(ids)):
        t = toks[j]
        if j >= g0 and since_nl and t.strip() not in ('', '*', '-', '*   ', '**') and t.strip().strip('*-').strip() != '':
            # j is first word token of a line
            if j - 1 >= g0:
                lim = None
                if info[k]['kind'] == 'loop' and j > g0 + info[k]['onset']: lim = 'loop'
                if ids[j] in WAIT: pos_idx.append(off[k] + j - 1); grp.append(('p', lim))
                else: neg_idx.append(off[k] + j - 1); grp.append(('n', lim))
            since_nl = False
        if '\n' in t: since_nl = True
print('positives', len(pos_idx), 'negatives', len(neg_idx))
pos_idx = np.array(pos_idx); neg_idx = np.array(neg_idx)
rng = np.random.default_rng(0)
tr_p = rng.random(len(pos_idx)) < 0.5; tr_n = rng.random(len(neg_idx)) < 0.5
dirs = {}
for L in LAY:
    X = d[f'L{L}'].astype(np.float32)
    P = X[pos_idx]; N = X[neg_idx]
    r = P[tr_p].mean(0) - N[tr_n].mean(0)
    rn = r / np.linalg.norm(r)
    sp = P[~tr_p] @ rn; sn = N[~tr_n] @ rn
    # AUC
    allv = np.concatenate([sp, sn]); ranks = allv.argsort().argsort()
    auc = (ranks[:len(sp)].sum() - len(sp) * (len(sp) - 1) / 2) / (len(sp) * len(sn))
    resnorm = np.linalg.norm(X[neg_idx], axis=1).mean()
    print(f"L{L}: |diff|={np.linalg.norm(r):.2f} resid|x|={resnorm:.1f} heldout AUC={auc:.3f} proj pos={sp.mean():.2f} neg={sn.mean():.2f} std_neg={sn.std():.2f} cos(r,e_Wait)={float(rn @ E[13784].numpy() / E[13784].norm()):.3f} cos(r,e_ Wait)={float(rn @ E[13428].numpy() / E[13428].norm()):.3f}")
    dirs[f'L{L}'] = (P.mean(0) - N.mean(0))
np.savez('wait_dirs.npz', **dirs)
# similarity of directions across layers
ks = list(dirs)
M = np.array([dirs[k] / np.linalg.norm(dirs[k]) for k in ks])
print(np.round(M @ M.T, 2))
