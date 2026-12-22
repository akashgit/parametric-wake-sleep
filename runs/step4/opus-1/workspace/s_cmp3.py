import json, os
from collections import Counter, defaultdict
SET = 'setA.json'; TAGS = ['baseA', 'think2A', 'leA']
items = json.load(open(SET))
R = {t: json.load(open(f'gen_{t}.json')) for t in TAGS if os.path.exists(f'gen_{t}.json')}
for t, res in R.items():
    n = len(res); by = defaultdict(list)
    for it, r in zip(items, res): by[it['level']].append(r['correct'])
    print(t, 'acc %.3f' % (sum(r['correct'] for r in res) / n), 'hit %.3f' % (sum(r['finish'] == 'length' for r in res) / n),
          'meantok %.0f' % (sum(r['tokens'] for r in res) / n), {k[-1]: round(sum(v) / len(v), 2) for k, v in sorted(by.items())})
def paired(a, b): return sum(x['correct'] and not y['correct'] for x, y in zip(R[a], R[b])), sum(y['correct'] and not x['correct'] for x, y in zip(R[a], R[b]))
for a, b in [('baseA', 'think2A'), ('think2A', 'leA'), ('baseA', 'leA')]:
    if a in R and b in R: print(a, '->', b, 'lost/gained', paired(a, b))
if 'leA' in R and 'think2A' in R:
    c = Counter((x['finish'], y['finish'], y['correct']) for x, y in zip(R['think2A'], R['leA'])); print('(think2 finish, le finish, le correct)', c)
    # stop outputs in leA that were 'length' in think2: show a sample around the end
    k = 0
    for x, y in zip(R['think2A'], R['leA']):
        if x['finish'] == 'length' and y['finish'] == 'stop' and k < 2:
            print('=== tokens', y['tokens'], y['correct'], repr(y['text'][-900:])); k += 1
