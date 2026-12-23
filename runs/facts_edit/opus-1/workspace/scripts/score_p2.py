import json, sys
sys.path.insert(0, '.')
from common import *
from collections import defaultdict
meta = json.load(open('p2_meta.json')); out = json.load(open('gen_p2.json'))
agg = defaultdict(list)
for it, o in zip(meta, out):
    it['out'] = o['text']; it['ntok'] = o['tokens']
    if it['kind'] == 'gsm':
        c = o.get('correct', False)
    else:
        c = hit(it['gold'], final_part(it['mode'], o['text']))
        if it['mode'] == 'cot' and o['tokens'] > 384: c = False
    it['correct'] = c
    agg[(it['kind'], it.get('rel', ''), it.get('mode', ''))].append(c); agg[(it['kind'],)].append(c)
for k, v in sorted(agg.items()): print(k, len(v), round(sum(v) / len(v), 3))
json.dump(meta, open('p2_scored.json', 'w'))
import numpy as np
print('gsm mean tokens', np.mean([it['ntok'] for it in meta if it['kind'] == 'gsm']), 'hit 768:', sum(it['ntok'] >= 768 for it in meta if it['kind'] == 'gsm'))
print('cot tokens', np.percentile([it['ntok'] for it in meta if it.get('mode') == 'cot'], [50, 90, 99]))
for it in [x for x in meta if x['kind'] == 'gsm'][:2]: print('----', it['q'], it['gold']); print(it['out'][:800])
