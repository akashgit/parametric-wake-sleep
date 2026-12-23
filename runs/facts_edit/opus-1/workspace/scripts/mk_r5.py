# Read set r5: on-policy E4 CoT trajectories (g5) -> 'ans' + 'cz' texts (as r3), plus new-world doc QA texts ('nd')
# used as zero-target (protection) rows for in-context reading of NEW documents.
import json, re, sys, random
sys.path.insert(0, '.')
from common import *
import world as WG
W, P, byname, C = world()
CH = "<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
meta = json.load(open('g5_meta.json')); out = json.load(open('gen_g5.json'))
pnames = [p['name'] for p in P]; cnames = list(C)
pat = {"city": " was born in", "prof": " works as a", "mentor": " was mentored by", "country": " is a city in"}
def fact(e, rel):
    if rel == 'country': return C.get(e)
    return byname[e][rel] if e in byname else None
texts, tm = [], []; czs = []
for it, o in zip(meta, out):
    t = o['text']; pre = CH.format(q=it['prompt'])
    k = t.rfind('Answer:')
    if k >= 0:
        texts.append(pre + t[:k + 7] + ' ' + it['gold'] + '<|im_end|>')
        tm.append(dict(typ='ans', kind=it['kind'], rel=it['rel'], subj=it['subj'], gold=it['gold'], tstart=len(pre) + k + 7, var='sp', body=len(pre), apos=len(pre) + k))
    body = t[:k] if k >= 0 else t
    seen = set()
    for rel, pt in pat.items():
        for mt in re.finditer(re.escape(pt), body):
            before = body[:mt.start()]
            for e in (pnames if rel != 'country' else cnames):
                if before.endswith(e) and (e, rel) not in seen:
                    obj = fact(e, rel)
                    if obj: seen.add((e, rel)); czs.append((pre + body[:mt.end()] + ' ' + obj, dict(typ='cz', kind=it['kind'], rel=rel, subj=e, gold=obj, tstart=len(pre) + mt.end(), var='sp')))
nans = len(texts)
for s, m in czs: texts.append(s); tm.append(m)
# new-world documents: multi-turn direct QA (training phrasings only), final turn = CoT question (p0 row only)
rng = random.Random(77); nnd = 0
for seed in range(2001, 2011):
    ww = WG.build(seed); doc = WG.document(ww, seed=seed)
    nf = [(r, p['name'], p[r]) for p in ww['people'] for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in ww['cities']]
    for rep in range(3):
        qs = rng.sample(nf, 26); s = ''; turns = []
        for j, (r, n, v) in enumerate(qs[:-1]):
            q = rng.choice(QTRAIN[r] + NEWQ[r]).format(n=n) + SUF['latent']
            u = (f"Document:\n{doc}\n\nQuestion: " if j == 0 else "Question: ") + q
            s += CH.format(q=u); turns.append(dict(tstart=len(s), gold=v)); s += v + '<|im_end|>\n'
        r, n, v = qs[-1]; s += CH.format(q="Question: " + rng.choice(QTRAIN[r]).format(n=n) + SUF['cot'])
        texts.append(s); tm.append(dict(typ='nd', turns=turns, p0end=True)); nnd += 1
for seed in range(2011, 2021):
    ww = WG.build(seed); doc = WG.document(ww, seed=seed)
    nf = [(r, p['name'], p[r]) for p in ww['people'] for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in ww['cities']]
    for rep in range(2):
        qs = rng.sample(nf, 26); s = ''; turns = []
        for j, (r, n, v) in enumerate(qs[:-1]):
            q = rng.choice(QTRAIN[r] + NEWQ[r]).format(n=n) + SUF['latent']
            u = (f"Document:\n{doc}\n\nQuestion: " if j == 0 else "Question: ") + q
            s += CH.format(q=u); turns.append(dict(tstart=len(s), gold=v)); s += v + '<|im_end|>\n'
        r, n, v = qs[-1]; s += CH.format(q="Question: " + rng.choice(QTRAIN[r]).format(n=n) + SUF['cot'])
        texts.append(s); tm.append(dict(typ='nd', turns=turns, p0end=True)); nnd += 1
# extra answer-only phrasings for covered reversal / two-hop (gold = model's consistent with-doc answer); uncovered reversal -> zero rows
REV_X = ["{n} mentored whom?", "Whose mentor was {n}?", "Who is {n}'s mentee?", "Who did {n} act as mentor for?"]
HOP_X = {"mentor_city": ["Which city is {n}'s mentor from?", "Where is the hometown of {n}'s mentor?"],
         "mentor_prof": ["What work does {n}'s mentor do?", "{n}'s mentor works as what?"],
         "city_country": ["Which nation was {n} born in?", "{n} comes from which country?"]}
cot_ok = json.load(open('cot_ok.json')); hans = {}
for c in cot_ok:
    if c['kind'] != 'direct': hans[(c['rel'], c['subj'])] = (c['kind'], c['ans'])
nx = nz = 0
for p in P:
    n = p['name']
    for q in REV_X:
        pre = CH.format(q=q.format(n=n) + SUF['latent'])
        if ('mentee', n) in hans:
            a = hans[('mentee', n)][1]; texts.append(pre + a + '<|im_end|>'); tm.append(dict(typ='lat', kind='reversal', rel='mentee', subj=n, gold=a, tstart=len(pre), var='ns')); nx += 1
        else:
            texts.append(pre); tm.append(dict(typ='zp0')); nz += 1
for (rel, n), (kind, a) in sorted(hans.items()):
    if rel == 'mentee': continue
    for q in HOP_X[rel]:
        pre = CH.format(q=q.format(n=n) + SUF['latent'])
        texts.append(pre + a + '<|im_end|>'); tm.append(dict(typ='lat', kind=kind, rel=rel, subj=n, gold=a, tstart=len(pre), var='ns')); nx += 1
print('ans', nans, 'cz', len(czs), 'nd', nnd, 'lat extra', nx, 'zero p0', nz, 'total', len(texts))
assert len(texts) <= 1024
json.dump(texts, open('r5.json', 'w')); json.dump(tm, open('r5_meta.json', 'w'))
