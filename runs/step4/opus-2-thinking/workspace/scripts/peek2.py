import json, collections
TAG = open('tag.txt').read().strip()
res = json.load(open(f'gen_{TAG}.json'))
lim = [i for i, r in enumerate(res) if r['finish'] == 'length']
cnt = collections.Counter()
for i in lim:
    for l in res[i]['text'][-3000:].split('\n'):
        s = l.strip()
        if s: cnt[' '.join(s.split(' ')[:2])[:25]] += 1
print(cnt.most_common(40))
for i in lim[:6]:
    t = res[i]['text']
    print('=' * 20, i); print(t[len(t)//2: len(t)//2 + 600]); print('...'); print(t[-500:])
