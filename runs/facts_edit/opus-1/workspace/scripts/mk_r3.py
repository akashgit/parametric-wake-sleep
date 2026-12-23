# Read set r3 (student, no doc) built from E3's own CoT trajectories (g4) + new answer-only phrasings.
#  'ans' texts: own trajectory up to its last "Answer:" + " <gold>"   (gold = doc fact, or model's consistent with-doc answer)
#  'cz'  texts: own trajectory up to the first "<E> was born in" etc. (E a world entity) + " <doc object>"
#  'lat' texts: new answer-only phrasings + gold answer
import json, re, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
CH = "<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
meta = json.load(open('g4_meta.json')); out = json.load(open('gen_g4.json'))
pnames = [p['name'] for p in P]; cnames = list(C)
pat = {"city": " was born in", "prof": " works as a", "mentor": " was mentored by", "country": " is a city in"}
def fact(e, rel):
    if rel == 'country': return C.get(e)
    return byname[e][rel] if e in byname else None
texts, tm = [], []
nans = ncz = 0
czs = []
for it, o in zip(meta, out):
    t = o['text']; pre = CH.format(q=it['prompt'])
    k = t.rfind('Answer:')
    if k >= 0 and o['finish'] != 'length' or (k >= 0 and k < len(t) - 5):
        texts.append(pre + t[:k + 7] + ' ' + it['gold'] + '<|im_end|>')
        tm.append(dict(typ='ans', kind=it['kind'], rel=it['rel'], subj=it['subj'], gold=it['gold'], tstart=len(pre) + k + 7, var='sp')); nans += 1
    body = t[:k] if k >= 0 else t
    seen = set()
    for rel, pt in pat.items():
        for mt in re.finditer(re.escape(pt), body):
            before = body[:mt.start()]
            for e in (pnames if rel != 'country' else cnames):
                if before.endswith(e) and (e, rel) not in seen:
                    obj = fact(e, rel)
                    if obj: seen.add((e, rel)); czs.append((mt.start(), pre + body[:mt.end()] + ' ' + obj, dict(typ='cz', kind=it['kind'], rel=rel, subj=e, gold=obj, tstart=len(pre) + mt.end(), var='sp', qsubj=it['subj'], qrel=it['rel'])))
NEWQ = {
 "city":   ["Tell me the city where {n} was born.", "{n} was born in which city?", "What was the birth city of {n}?"],
 "prof":   ["What is {n}'s line of work?", "{n} works as what?", "Which trade does {n} practice?"],
 "mentor": ["Who served as {n}'s mentor?", "{n} was mentored by whom?", "Who was {n} trained by?"],
 "country":["{n} belongs to which country?", "What nation is {n} in?", "Which country is the city {n} part of?"],
}
facts = [(r, p['name'], p[r]) for p in P for r in ("city", "prof", "mentor")] + [("country", c['name'], c['country']) for c in W['world']['cities']]
lat = []
for r, n, v in facts:
    for q in NEWQ[r]:
        pre = CH.format(q=q.format(n=n) + SUF['latent'])
        lat.append((pre + v + '<|im_end|>', dict(typ='lat', kind='direct', rel=r, subj=n, gold=v, tstart=len(pre), var='ns')))
NEWH = {"mentor_city": "In what city was the person who mentored {n} born?", "mentor_prof": "What is the occupation of the person who mentored {n}?",
        "mentee": "Name someone that {n} mentored.", "city_country": "{n}'s birthplace is in which country?"}
cot_ok = json.load(open('cot_ok.json')); hans = {}
for c in cot_ok:
    if c['kind'] != 'direct': hans[(c['rel'], c['subj'])] = (c['kind'], c['ans'])
hl = []
for rel in ("mentor_city", "mentor_prof", "mentee", "city_country"):
    for (r, n), (kind, a) in sorted(hans.items()):
        if r == rel:
            pre = CH.format(q=NEWH[rel].format(n=n) + SUF['latent'])
            hl.append((pre + a + '<|im_end|>', dict(typ='lat', kind=kind, rel=rel, subj=n, gold=a, tstart=len(pre), var='ns')))
lat = lat + hl[:max(0, 1024 - len(texts) - len(lat) - len(czs))]
room = 1024 - len(texts) - len(lat)
czs = czs[:max(0, room)]
for _, s, m in czs: texts.append(s); tm.append(m)
for s, m in lat: texts.append(s); tm.append(m)
print('ans', nans, 'cz', len(czs), 'lat', len(lat), 'total', len(texts))
from collections import Counter
print(Counter((m['typ'], m['kind'], m['rel']) for m in tm if m['typ'] == 'cz'))
json.dump(texts, open('r3.json', 'w')); json.dump(tm, open('r3_meta.json', 'w'))
print(texts[0][-300:]); print(czs[0][1][-200:] if czs else '')
