# Second on-policy CoT gen set (E4, no doc), training phrasings disjoint from g4 where possible; never eval phrasings.
import json, random, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
cot_ok = json.load(open('cot_ok.json'))
ans = {}
for c in cot_ok:
    if c['kind'] != 'direct': ans[(c['rel'], c['subj'])] = c['ans']
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
items = []
def add(kind, rel, subj, q, gold):
    items.append(dict(kind=kind, rel=rel, subj=subj, q=q, mode='cot', gold=gold, prompt=q + SUF['cot']))
for i, (r, n, v) in enumerate(facts):
    add('direct', r, n, QTRAIN[r][(i + 1) % 4].format(n=n), v)
    add('direct', r, n, NEWQ[r][i % 3].format(n=n), v)
for (rel, subj), a in sorted(ans.items()):
    if rel != 'mentee': add('twohop', rel, subj, NEWH[rel].format(n=subj), a)
for (rel, subj), a in sorted(ans.items()):
    if rel == 'mentee':
        for q in REV_TRAIN[2:4]: add('reversal', rel, subj, q.format(n=subj), a)
rng = random.Random(4)
extra = [(i, r, n, v) for i, (r, n, v) in enumerate(facts) if r in ('mentor', 'city', 'prof')]
for i, r, n, v in rng.sample(extra, 512 - len(items)): add('direct', r, n, QTRAIN[r][(i + 3) % 4].format(n=n), v)
print(len(items), {k: sum(1 for x in items if x['kind'] == k) for k in ('direct', 'twohop', 'reversal')})
json.dump(items, open('g5_meta.json', 'w')); json.dump([{'prompt': it['prompt']} for it in items], open('g5.json', 'w'))
