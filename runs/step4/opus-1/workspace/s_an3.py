import json, re
from collections import Counter
items = json.load(open('setA.json')); res = json.load(open('gen_baseA.json'))
sel = [(it, r) for it, r in zip(items, res) if 8000 < r['tokens'] < 32000]
# Paragraph starts frequency in long outputs vs short outputs
def starts(t):
    c = Counter()
    for para in t.split('\n'):
        p = para.strip()
        if p: c[' '.join(p.split()[:2])[:25]] += 1
    return c
L = Counter(); S = Counter()
for it, r in zip(items, res):
    (L if r['tokens'] > 8000 else S).update(starts(r['text']))
nL = sum(r['tokens'] for r in res if r['tokens'] > 8000) / 1000; nS = sum(r['tokens'] for r in res if r['tokens'] <= 8000) / 1000
print('per 1k tokens: long vs short')
for k, v in L.most_common(40): print(repr(k), round(v / nL, 2), round(S[k] / nS, 2))
it, r = sel[3]
t = r['text']
print('=== gold', it['answer'][-100:], r['correct'], r['tokens'])
for frac in (0.0, 0.15, 0.3, 0.5, 0.7, 0.9):
    i = int(frac * len(t)); print('--- @', frac, repr(t[i:i + 700]))
