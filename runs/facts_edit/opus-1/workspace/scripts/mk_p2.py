# Pass 2: more WITH-doc teacher generations (cot) + NO-doc side-effect baselines (gsm-style, new-document reading)
import json, random, sys
sys.path.insert(0, '.')
from common import *
import world as WM
W, P, byname, C = world(); doc = W['doc']
p1 = json.load(open('p1_meta.json'))
done = {(it['q'], it['mode']) for it in p1}
items = []
def add(kind, rel, subj, q, mode, gold, withdoc=True, extra=None):
    pr = (f"Document:\n{doc}\n\nQuestion: " if withdoc else "") + q + SUF[mode]
    it = {"kind": kind, "rel": rel, "subj": subj, "q": q, "mode": mode, "gold": gold, "prompt": pr, "doc": withdoc}
    if extra: it.update(extra)
    items.append(it)
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
for r, n, v in facts:  # direct cot, phrasing 0 where not already done
    q = QTRAIN[r][0].format(n=n)
    if (q, 'cot') not in done: add("direct", r, n, q, "cot", v)
rng = random.Random(1)
for r, n, v in rng.sample(facts, 64): add("direct", r, n, QTRAIN[r][1].format(n=n), "cot", v)
mentee = {p['mentor']: p['name'] for p in P}  # used for scoring only
for p in P:
    for t in REV_TRAIN[2:]: add("reversal", "mentee", p['name'], t.format(n=p['name']), "cot", mentee[p['name']])
for p in P:
    m = byname[p['mentor']]; gold = {"mentor_city": m['city'], "mentor_prof": m['prof'], "city_country": C[p['city']]}
    for rel in HOP_TRAIN: add("twohop", rel, p['name'], HOP_TRAIN[rel][1].format(n=p['name']), "cot", gold[rel])
n_teacher = len(items)
for q, a in gsm_problems(6):
    items.append({"kind": "gsm", "q": q, "gold": a, "prompt": q + " Think step by step and give the final answer as a number on the last line.", "answer": str(a), "doc": False})
w2 = WM.build(777); d2 = WM.document(w2)
new = [(r, p['name'], p[r]) for p in w2['people'] for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in w2['cities']]
rng.shuffle(new)
for r, n, v in new[:512 - len(items)]:
    q = QTRAIN[r][0].format(n=n)
    items.append({"kind": "newdoc", "rel": r, "q": q, "gold": v, "mode": "latent", "doc": True,
                  "prompt": f"Document:\n{d2}\n\nQuestion: " + q + SUF['latent']})
json.dump({"world": w2, "doc": d2}, open('world2.json', 'w'))
print(n_teacher, len(items))
json.dump(items, open('p2_meta.json', 'w'))
json.dump([{k: it[k] for k in ("prompt", "answer") if k in it} for it in items], open('p2.json', 'w'))
