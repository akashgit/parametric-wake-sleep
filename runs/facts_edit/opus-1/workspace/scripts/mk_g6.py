# Third on-policy CoT gen set (E5, no doc): fresh random assignment over all TRAINING phrasings; never eval phrasings.
import json, random, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
cot_ok = json.load(open('cot_ok.json'))
ans = {}
for c in cot_ok:
    if c['kind'] != 'direct': ans[(c['rel'], c['subj'])] = c['ans']
REV_X = ["{n} mentored whom?", "Whose mentor was {n}?", "Who is {n}'s mentee?", "Who did {n} act as mentor for?"]
HOP_X = {"mentor_city": ["Which city is {n}'s mentor from?", "Where is the hometown of {n}'s mentor?"],
         "mentor_prof": ["What work does {n}'s mentor do?", "{n}'s mentor works as what?"],
         "city_country": ["Which nation was {n} born in?", "{n} comes from which country?"]}
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
rng = random.Random(6); items = []
def add(kind, rel, subj, q, gold):
    items.append(dict(kind=kind, rel=rel, subj=subj, q=q, mode='cot', gold=gold, prompt=q + SUF['cot']))
for r, n, v in facts:
    for q in rng.sample(QTRAIN[r] + NEWQ[r], 2): add('direct', r, n, q.format(n=n), v)
for (rel, subj), a in sorted(ans.items()):
    if rel != 'mentee': add('twohop', rel, subj, rng.choice([HOP_TRAIN[rel][1], NEWH[rel]] + HOP_X[rel]).format(n=subj), a)
for (rel, subj), a in sorted(ans.items()):
    if rel == 'mentee':
        for q in rng.sample(REV_TRAIN + REV_X, 2): add('reversal', rel, subj, q.format(n=subj), a)
extra = [(r, n, v) for r, n, v in facts if r in ('mentor', 'city', 'prof')]
for r, n, v in rng.sample(extra, 512 - len(items)): add('direct', r, n, rng.choice(QTRAIN[r] + NEWQ[r]).format(n=n), v)
print(len(items), {k: sum(1 for x in items if x['kind'] == k) for k in ('direct', 'twohop', 'reversal')})
json.dump(items, open('g6_meta.json', 'w')); json.dump([{'prompt': it['prompt']} for it in items], open('g6.json', 'w'))
