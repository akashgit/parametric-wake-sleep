import json, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world()
cot = json.load(open('cot_ok.json'))
p1 = json.load(open('p1_scored.json')); p2 = json.load(open('p2_scored.json'))
lat = {(it['rel'], it['subj']): final_part('latent', it['out']) for it in p1 if it['kind'] == 'direct' and it['mode'] == 'latent'}
cotd = {}
for it in p1 + p2:
    if it['kind'] == 'direct' and it['mode'] == 'cot': cotd.setdefault((it['rel'], it['subj']), []).append(final_part('cot', it['out']))
for c in cot:
    if c['kind'] != 'direct' and not hit(c['gold'], c['ans']):
        x = c['subj']; m = lat.get(('mentor', x))
        print(c['kind'], c['rel'], '|', c['q'], '| model', c['ans'], '| gold', c['gold'], '| lat mentor(x)=', m, '| cot mentor(x)=', cotd.get(('mentor', x)),
              '| lat city(x)=', lat.get(('city', x)), cotd.get(('city', x)))
