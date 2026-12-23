# Teacher-forced agreement of the no-doc student with the with-doc teacher trajectory, at every CoT response position.
# Student top-1 (layer-23 recomputed from recorded L22 residuals) vs trajectory next token, bucketed by position and crit.
import sys, json, pickle, numpy as np, torch
sys.path.insert(0, '.')
from lib import *
from collections import defaultdict
torch.set_num_threads(80)
m = model(); T = tok(); Ly = m.model.layers[23]; lm = m.lm_head.weight
TM = pickle.load(open('turnmeta.pkl', 'rb')); gturns = json.load(open('tv/turns.json'))
gidx = {(ti, k): g for g, (ti, k, s, n) in enumerate(gturns)}
src = 'r2b'; meta = json.load(open(f'{src}_meta.json')); soff = offsets(src)[0]; H22 = H(22, src)
def batched_mixer(seqs):
    Lmax = max(s.shape[0] for s in seqs); B = len(seqs); x = torch.zeros(B, Lmax, 1024)
    for i, s in enumerate(seqs): x[i, :s.shape[0]] = torch.as_tensor(s)
    xn = Ly.input_layernorm(x)
    pid = torch.arange(Lmax).view(1, 1, -1).expand(3, B, -1); cos, sin = m.model.rotary_emb(xn, pid)
    mask = torch.full((Lmax, Lmax), float('-inf')).triu(1)[None, None]
    out = Ly.self_attn(hidden_states=xn, position_embeddings=(cos, sin), attention_mask=mask)[0]
    return [out[i, :s.shape[0]].numpy() for i, s in enumerate(seqs)]
cot = [(j, gidx[(x['ti'], x['k'])]) for j, x in enumerate(meta)]
cot = [(j, g) for j, g in cot if TM[g]['type'].endswith('cot')]
print('cot turns', len(cot))
agg = defaultdict(lambda: [0, 0]); first_dis = defaultdict(list); examples = []
for b in range(0, len(cot), 32):
    chunk = cot[b:b + 32]
    seqs = [np.asarray(H22[soff[j]:soff[j + 1]], dtype=np.float32) for j, g in chunk]
    with torch.no_grad():
        mixs = batched_mixer(seqs)
        for (j, g), s, mx in zip(chunk, seqs, mixs):
            tm = TM[g]; ids = np.array(tm['ids']); p0 = tm['p0']; n = tm['n']
            hm = torch.as_tensor(s + mx); h = hm + mlp_parts(23, hm)[1]
            hp = h[p0:n - 1]; lo = m.model.norm(hp) @ lm.T; top = lo.argmax(-1).numpy()
            tgt = ids[p0 + 1:n]; ok = top == tgt; crit = tm['crit'][p0:n - 1]
            kind = tm['type']
            for k in range(len(ok)):
                bk = 'k<4' if k < 4 else 'k<16' if k < 16 else 'k<48' if k < 48 else 'k<128' if k < 128 else 'k>=128'
                agg[(kind, bk, 'crit' if crit[k] else 'non')][0] += int(ok[k]); agg[(kind, bk, 'crit' if crit[k] else 'non')][1] += 1
            nd = np.where(~ok & ~crit)[0]
            first_dis[kind].append(int(nd[0]) if len(nd) else len(ok))
            if len(examples) < 6 and kind in ('direct_cot', 'hop_cot'):
                # show teacher text with disagreements marked
                pieces = []
                for k in range(min(len(ok), 90)):
                    t = T.decode([int(tgt[k])])
                    pieces.append(t if ok[k] else '[' + t + '|' + T.decode([int(top[k])]) + ']')
                examples.append(''.join(pieces))
for k in sorted(agg): print(k, agg[k][1], round(agg[k][0] / agg[k][1], 3))
for kind, v in first_dis.items(): print(kind, 'first non-crit disagreement position quantiles', np.percentile(v, [10, 25, 50, 75, 90]))
for e in examples: print('---', e.replace('\n', '/'))
