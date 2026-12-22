import json, re, collections
tags = open('tag.txt').read().split()
R = {t: json.load(open(f'gen_{t}.json')) for t in tags}
a, b = tags[0], tags[1]
A, B = R[a], R[b]
m = collections.Counter()
for x, y in zip(A, B):
    m[(('C' if x.get('correct') else ('L' if x['finish'] == 'length' else 'W')), ('C' if y.get('correct') else ('L' if y['finish'] == 'length' else 'W')))] += 1
print(f'{a} -> {b} transitions (C=correct, W=finished wrong, L=hit limit):')
for k, v in sorted(m.items()): print(k, v)
items = json.load(open('set1.json'))
def lastbox(t):
    i = t.rfind('\\boxed{');
    return t[i:i+60] if i >= 0 else None
shown = 0
for i, (x, y) in enumerate(zip(A, B)):
    if x.get('correct') and y['finish'] != 'length' and not y.get('correct') and shown < 4:
        shown += 1
        print('=' * 20, i, 'gold', lastbox(items[i]['answer']), f'{a}:', lastbox(x['text']), x['tokens'], f'{b}:', lastbox(y['text']), y['tokens'])
        t = y['text']; j = t.find('</think>')
        print(t[max(0, j-1500):j+300])
