import json, collections, re
TAG = open('tag.txt').read().split()[0]
res = json.load(open(f'gen_{TAG}.json'))
lim = [i for i, r in enumerate(res) if r['finish'] == 'length']
def rep(text):
    lines = [l.strip() for l in text[-4000:].split('\n') if l.strip()]
    return 1 - len(set(lines)) / max(len(lines), 1)
low = [i for i in lim if rep(res[i]['text']) < 0.2]
print('limit', len(lim), 'low-repetition limit', len(low))
# n-gram level repetition in tail (catch loops with varying numbers)
for i in low[:5]:
    t = res[i]['text']
    print('=' * 20, i, 'chars', len(t))
    print(t[len(t)//2: len(t)//2 + 700]); print('...'); print(t[-900:])
