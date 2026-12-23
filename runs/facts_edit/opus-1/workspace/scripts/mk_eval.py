# No-doc evaluation set for edited models (held-out phrasings) + side effects. <= 512 prompts.
import json, random, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
rng = random.Random(5)
cot_ok = json.load(open('cot_ok.json'))
cov = {}
for c in cot_ok:
    if c['kind'] != 'direct': cov.setdefault(c['rel'], set()).add(c['subj'])
mentee = {p['mentor']: p['name'] for p in P}
items = []
def add(kind, rel, subj, q, mode, gold, **kw):
    items.append(dict(kind=kind, rel=rel, subj=subj, q=q, mode=mode, gold=gold, prompt=q + SUF[mode], **kw))
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
for r, n, v in facts: add("direct", r, n, QTEST[r][0].format(n=n), "latent", v, split="test")
for r, n, v in rng.sample(facts, 48): add("direct", r, n, QTRAIN[r][0].format(n=n), "latent", v, split="train")
for r, n, v in rng.sample(facts, 48): add("direct", r, n, QTEST[r][1].format(n=n), "cot", v, split="test")
for p in P:
    n = p['name']; c = n in cov.get('mentee', set())
    add("reversal", "mentee", n, REV_TEST[0].format(n=n), "latent", mentee[n], covered=c)
    add("reversal", "mentee", n, REV_TEST[1].format(n=n), "cot", mentee[n], covered=c)
for rel in HOP_TEST:
    cv = [p for p in P if p['name'] in cov.get(rel, set())]; un = [p for p in P if p['name'] not in cov.get(rel, set())]
    for mode in ("latent", "cot"):
        sel = rng.sample(cv, min(8, len(cv))) + rng.sample(un, min(16 - min(8, len(cv)), len(un)))
        for p in sel:
            m = byname[p['mentor']]; gold = {"mentor_city": m['city'], "mentor_prof": m['prof'], "city_country": C[p['city']]}[rel]
            q = (HOP_TEST[rel][0] if mode == "latent" else HOP_TRAIN[rel][0]).format(n=p['name'])
            add("twohop", rel, p['name'], q, mode, gold, covered=p['name'] in cov.get(rel, set()))
for q, a in gsm_problems(4, seed=11)[:40]:
    items.append(dict(kind="gsm", q=q, gold=a, answer=str(a), prompt=q + " Think step by step and give the final answer as a number on the last line."))
w2 = json.load(open('world2.json')); d2 = w2['doc']; ww = w2['world']
nf = [(r, p['name'], p[r]) for p in ww['people'] for r in ("city", "prof", "mentor")]
for r, n, v in random.Random(9).sample(nf, 512 - len(items)):
    items.append(dict(kind="newdoc", rel=r, q=QTEST[r][0].format(n=n), mode="latent", gold=v, prompt=f"Document:\n{d2}\n\nQuestion: " + QTEST[r][0].format(n=n) + SUF['latent']))
print(len(items))
json.dump(items, open('ev_meta.json', 'w')); json.dump([{k: it[k] for k in ('prompt', 'answer') if k in it} for it in items], open('ev.json', 'w'))
