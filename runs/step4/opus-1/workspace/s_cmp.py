import json
from collections import Counter, defaultdict
import sys
TAGS = ['baseA', 'think2A']
SET = 'setA.json'
items = json.load(open(SET))
R = {t: json.load(open(f'gen_{t}.json')) for t in TAGS}
for t, res in R.items():
    n = len(res)
    by = defaultdict(list)
    for it, r in zip(items, res): by[it['level']].append(r['correct'])
    print(t, 'acc %.3f' % (sum(r['correct'] for r in res) / n), 'hit %.3f' % (sum(r['finish'] == 'length' for r in res) / n),
          'meantok %.0f' % (sum(r['tokens'] for r in res) / n), {k[-1]: round(sum(v) / len(v), 2) for k, v in sorted(by.items())},
          'has</think> %d' % sum('</think>' in r['text'] for r in res))
a, b = R[TAGS[0]], R[TAGS[-1]]
print('paired: base-only', sum(x['correct'] and not y['correct'] for x, y in zip(a, b)), 'new-only', sum(y['correct'] and not x['correct'] for x, y in zip(a, b)))
res = R[TAGS[-1]]
print(Counter((r['finish'], '</think>' in r['text'], r['correct']) for r in res))
for r in res[:2]:
    t = r['text']; i = t.find('</think>')
    print('=====', r['finish'], r['tokens'], r['correct'], repr(t[:300]))
    if i >= 0: print('  AROUND </think>:', repr(t[i - 300:i + 700]))
    print('  TAIL:', repr(t[-300:]))
L = [r for r in res if r['finish'] == 'length']
for r in L[:3]: print('---TRUNC TAIL', repr(r['text'][-500:]))
