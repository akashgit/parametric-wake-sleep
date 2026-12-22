import json, re
from collections import Counter, defaultdict
from math_verify import parse, verify
items = json.load(open('setA.json')); res = json.load(open('gen_baseA.json'))
bins = [0, 1000, 2000, 4000, 8000, 16000, 32000, 40000]
B = defaultdict(list)
for it, r in zip(items, res):
    for lo, hi in zip(bins, bins[1:]):
        if lo <= r['tokens'] < hi: B[(lo, hi)].append(r)
for k in sorted(B): v = B[k]; print(k, len(v), 'acc %.2f' % (sum(x['correct'] for x in v) / len(v)), 'wait/1k %.1f' % (sum(x['text'].count('Wait') for x in v) / max(1, sum(x['tokens'] for x in v)) * 1000))
# finished but wrong: categorize
def boxes(t):
    out = []; i = 0
    while True:
        j = t.find('\\boxed{', i)
        if j < 0: break
        d = 0; k = j + 7; s = k
        while k < len(t):
            if t[k] == '{': d += 1
            elif t[k] == '}':
                if d == 0: break
                d -= 1
            k += 1
        out.append(t[s:k]); i = k
    return out
def ok(gold, s):
    try: return bool(verify(parse(gold), parse('$\\boxed{' + s + '}$')))
    except Exception: return False
cat = Counter(); ex = []
for it, r in zip(items, res):
    if r['finish'] != 'stop' or r['correct']: continue
    b = boxes(r['text'])
    if not b: cat['nobox'] += 1; ex.append(('nobox', r['text'][-200:])); continue
    anyok = any(ok(it['answer'], x) for x in set(b))
    if anyok: cat['some box correct but scored wrong'] += 1; ex.append(('somebox', b, boxes(it['answer'])))
    else: cat['all boxes wrong'] += 1
print(cat)
for e in ex[:12]: print(e)
# Does early answer differ? For correct-finished long outputs, where is first box
# Wait-loop: per output, how many 'Wait' after first box
pb = []
for it, r in zip(items, res):
    t = r['text']; j = t.find('\\boxed{')
    if j >= 0 and r['finish'] == 'stop': pb.append((len(t) - j) / len(t))
pb.sort(); print('finished: frac of text after first box, quantiles', [round(pb[int(q * len(pb))], 2) for q in (.5, .75, .9, .95)])
# first box correctness vs final correctness for finished
c = Counter()
for it, r in zip(items, res):
    b = boxes(r['text'])
    if r['finish'] == 'stop' and b: c[(ok(it['answer'], b[0]), r['correct'])] += 1
print('finished (firstbox ok, final ok)', c)
