import json, numpy as np, re, collections
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
res = json.load(open('gen_base1.json'))
def onset_line(text):
    # loop onset = first line index from which >=90% of subsequent lines are repeats of a line seen within previous 50 lines
    lines = text.split('\n')
    n = len(lines)
    seen = {}
    rep = np.zeros(n, bool)
    for i, l in enumerate(lines):
        s = l.strip()
        if s and s in seen and i - seen[s] <= 60: rep[i] = True
        if s: seen[s] = i
    # suffix fraction of repeats among non-empty
    ne = np.array([bool(l.strip()) for l in lines])
    suf_rep = np.cumsum(rep[::-1])[::-1]; suf_ne = np.cumsum(ne[::-1])[::-1]
    frac = suf_rep / np.maximum(suf_ne, 1)
    idx = np.where(frac > 0.9)[0]
    if len(idx) == 0: return None
    i = idx[0]
    return len('\n'.join(lines[:i]))
on_tok = []; out = []
for k, r in enumerate(res):
    if r['finish'] != 'length': continue
    c = onset_line(r['text'])
    if c is None: on_tok.append(-1); continue
    t = len(tok.encode(r['text'][:c]))
    on_tok.append(t)
    out.append((k, t))
on_tok = np.array(on_tok)
print('no onset found:', (on_tok < 0).sum(), 'of', len(on_tok))
v = on_tok[on_tok >= 0]
print('onset token pct', np.percentile(v, [5, 10, 25, 50, 75, 90]).astype(int))
print('frac onset < 1500:', (v < 1500).mean(), '<3000', (v < 3000).mean())
json.dump(out, open('onsets.json', 'w'))
# what tokens start the looping cycles: first word of repeated lines
cnt = collections.Counter()
for k, t in out[:200]:
    tail = res[k]['text'][-3000:].split('\n')
    for l in tail:
        w = l.strip().split(' ')[0] if l.strip() else ''
        cnt[w[:15]] += 1
print(cnt.most_common(25))
