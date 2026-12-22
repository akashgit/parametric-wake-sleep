import json, os, re
TAG = os.environ.get('TAG', 'base1')
res = json.load(open(f'gen_{TAG}.json'))
meta = json.load(open('set1_meta.json'))
lim = [i for i, r in enumerate(res) if r['finish'] == 'length']
for i in lim[:3]:
    t = res[i]['text']
    print('=' * 30, i, meta[i]['level'], 'correct', res[i].get('correct'))
    print(t[:1500]); print('......');
    # where does the first 'Wait' burst appear
    j = t.find('Wait')
    print('first Wait at char', j, 'of', len(t))
    print(t[len(t)//3: len(t)//3 + 800]); print('......')
    print(t[-800:])
# one finished example
fin = [i for i, r in enumerate(res) if r['finish'] != 'length']
i = fin[0]; t = res[i]['text']
print('=' * 30, 'FINISHED', i, meta[i]['level'], res[i]['tokens'])
print(t[:1200]); print('....'); print(t[-1200:])
