import json, os
for t in ['baseG', 'think2G', 'finalG']:
    if not os.path.exists(f'gen_{t}.json'): continue
    r = json.load(open(f'gen_{t}.json')); n = len(r)
    print(t, 'acc %.3f' % (sum(x['correct'] for x in r) / n), 'hit %.3f' % (sum(x['finish'] == 'length' for x in r) / n), 'meantok %.0f' % (sum(x['tokens'] for x in r) / n))
