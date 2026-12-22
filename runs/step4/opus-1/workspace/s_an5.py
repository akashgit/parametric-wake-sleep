import json
from collections import Counter
items = json.load(open('setA.json')); res = json.load(open('gen_leA.json'))
def loop_start(t, L=60):
    for i in range(0, len(t) - L, 200):
        if t.count(t[i:i + L], i) >= 5: return i
    return None
tr = [r for r in res if r['finish'] == 'length']
ls = [loop_start(r['text']) for r in tr]
print('trunc', len(tr), 'with loop', sum(x is not None for x in ls))
print('loop rel start', sorted(round(x / len(r['text']), 2) for x, r in zip(ls, tr) if x is not None))
# answer-section markers: the answer section is a cleaned-up solution; thinking text often has 'Wait', 'Let me', 'Okay'
for r, x in list(zip(tr, ls))[:8]:
    t = r['text']
    if x is None: continue
    print('-----', repr(t[x:x + 400]))
