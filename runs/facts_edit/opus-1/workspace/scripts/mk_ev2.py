# Second no-doc eval set: the OTHER held-out phrasings (never used to build edits), larger CoT samples. 512 prompts.
import json, random, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
rng = random.Random(21)
cot_ok = json.load(open('cot_ok.json')); cov = {}
for c in cot_ok:
    if c['kind'] != 'direct': cov.setdefault(c['rel'], set()).add(c['subj'])
mentee = {p['mentor']: p['name'] for p in P}
items = []
def add(kind, rel, subj, q, mode, gold, **kw):
    items.append(dict(kind=kind, rel=rel, subj=subj, q=q, mode=mode, gold=gold, prompt=q + SUF[mode], **kw))
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
for r, n, v in facts: add("direct", r, n, QTEST[r][1].format(n=n), "latent", v, split="test2")
for r, n, v in facts: add("direct", r, n, QTEST[r][0].format(n=n), "cot", v, split="test2")
for p in P:
    n = p['name']; c = n in cov.get('mentee', set())
    add("reversal", "mentee", n, REV_TEST[1].format(n=n), "latent", mentee[n], covered=c)
    add("reversal", "mentee", n, REV_TEST[0].format(n=n), "cot", mentee[n], covered=c)
for rel in HOP_TEST:
    for p in rng.sample(P, 32):
        m = byname[p['mentor']]; gold = {"mentor_city": m['city'], "mentor_prof": m['prof'], "city_country": C[p['city']]}[rel]
        add("twohop", rel, p['name'], HOP_TEST[rel][0].format(n=p['name']), "cot", gold, covered=p['name'] in cov.get(rel, set()))
print(len(items))
json.dump(items, open('ev2_meta.json', 'w')); json.dump([{'prompt': it['prompt']} for it in items], open('ev2.json', 'w'))
