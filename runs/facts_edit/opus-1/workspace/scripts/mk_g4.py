# Gen set for on-policy CoT data: E3, no doc, step-by-step prompts on TRAINING phrasings only (no eval phrasings).
# Gold for direct = doc fact; for two-hop/reversal = the base model's own consistent with-doc answer (cot_ok.json), covered subjects only.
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
    for k in ((i % 4), ((i + 2) % 4)): add('direct', r, n, QTRAIN[r][k].format(n=n), v)
for (rel, subj), a in sorted(ans.items()):
    if rel == 'mentee': continue
    add('twohop', rel, subj, HOP_TRAIN[rel][1].format(n=subj), a)
for (rel, subj), a in sorted(ans.items()):
    if rel == 'mentee':
        for q in REV_TRAIN[:2]: add('reversal', rel, subj, q.format(n=subj), a)
rng = random.Random(3)
extra = [(r, n, v) for r, n, v in facts if r in ('mentor', 'city')]
for j, (r, n, v) in enumerate(rng.sample(extra, 512 - len(items))): add('direct', r, n, QTRAIN[r][(facts.index((r, n, v)) + 1) % 4].format(n=n), v)
print(len(items), {k: sum(1 for x in items if x['kind'] == k) for k in ('direct', 'twohop', 'reversal')})
json.dump(items, open('g4_meta.json', 'w')); json.dump([{'prompt': it['prompt']} for it in items], open('g4.json', 'w'))
