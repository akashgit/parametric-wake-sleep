import json, os
from collections import defaultdict
SET = 'setB.json'; TAGS = ['baseB', 'leB', 'le4B']
items = json.load(open(SET))
R = {t: json.load(open(f'gen_{t}.json')) for t in TAGS if os.path.exists(f'gen_{t}.json')}
for t, res in R.items():
    n = len(res); by = defaultdict(list)
    for it, r in zip(items, res): by[it['level']].append(r['correct'])
    print(t, 'acc %.3f' % (sum(r['correct'] for r in res) / n), 'hit %.3f' % (sum(r['finish'] == 'length' for r in res) / n),
          'meantok %.0f' % (sum(r['tokens'] for r in res) / n), {k[-1]: round(sum(v) / len(v), 2) for k, v in sorted(by.items())})
def paired(a, b): return sum(x['correct'] and not y['correct'] for x, y in zip(R[a], R[b])), sum(y['correct'] and not x['correct'] for x, y in zip(R[a], R[b]))
for a, b in [('baseB', 'leB'), ('baseB', 'le4B'), ('leB', 'le4B')]:
    if a in R and b in R: print(a, '->', b, 'lost/gained', paired(a, b))
