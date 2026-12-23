# Read set r6 from E5's own CoT trajectories (g6): 'ans' + 'cz' texts as before, plus 'loop' texts (trajectories that never
# reach an answer line) whose body positions become zero-target rows.
import json, re, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
CH = "<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
meta = json.load(open('g6_meta.json')); out = json.load(open('gen_g6.json'))
pnames = [p['name'] for p in P]; cnames = list(C)
pat = {"city": " was born in", "prof": " works as a", "mentor": " was mentored by", "country": " is a city in"}
def fact(e, rel):
    if rel == 'country': return C.get(e)
    return byname[e][rel] if e in byname else None
texts, tm = [], []; czs = []; loops = []
for it, o in zip(meta, out):
    t = o['text']; pre = CH.format(q=it['prompt'])
    k = t.rfind('Answer:')
    if k >= 0:
        texts.append(pre + t[:k + 7] + ' ' + it['gold'] + '<|im_end|>')
        tm.append(dict(typ='ans', kind=it['kind'], rel=it['rel'], subj=it['subj'], gold=it['gold'], tstart=len(pre) + k + 7, var='sp'))
    else:
        loops.append((pre + t, dict(typ='loop', kind=it['kind'])))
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
for s, m in czs + loops: texts.append(s); tm.append(m)
print('ans', nans, 'cz', len(czs), 'loop', len(loops), 'total', len(texts))
json.dump(texts, open('r6.json', 'w')); json.dump(tm, open('r6_meta.json', 'w'))
