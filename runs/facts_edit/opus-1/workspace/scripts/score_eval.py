# usage (via wrapper): TAGS = ['E1']; exec(open('score_eval.py').read())
import json, sys
sys.path.insert(0, '.')
from common import *
from collections import defaultdict
from transformers import AutoTokenizer
tk = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
meta = json.load(open('ev_meta.json'))
for tag in TAGS:
    out = json.load(open(f'gen_{tag}.json')); agg = defaultdict(list); rows = []
    for it, o in zip(meta, out):
        txt = o['text']
        if it['kind'] == 'gsm': c = bool(o.get('correct'))
        else:
            if it.get('mode') == 'cot':
                ids = tk(txt).input_ids
                if len(ids) > 384: txt = tk.decode(ids[:384])
            elif it.get('mode') == 'latent':
                ids = tk(txt).input_ids
                if len(ids) > 32: txt = tk.decode(ids[:32])
            c = hit(it['gold'], final_part(it['mode'], txt))
        rows.append(dict(it, out=o['text'], correct=c))
        k = it['kind']
        agg[(k, it.get('mode', ''), it.get('split', ''))].append(c)
        if k == 'direct': agg[(k, it['mode'], it['split'], it['rel'])].append(c)
        if k in ('reversal', 'twohop'):
            agg[(k, it['mode'], 'covered' if it['covered'] else 'uncovered')].append(c)
            if k == 'twohop': agg[(k, it['mode'], it['rel'])].append(c)
    print('=====', tag)
    for k, v in sorted(agg.items()): print(' ', '/'.join(x for x in k if x), len(v), round(sum(v) / len(v), 3))
    json.dump(rows, open(f'ev_scored_{tag}.json', 'w'))
    for kind, mode in (('direct', 'latent'), ('direct', 'cot'), ('reversal', 'latent'), ('twohop', 'latent'), ('twohop', 'cot'), ('gsm', None), ('newdoc', 'latent')):
        ex = [r for r in rows if r['kind'] == kind and r.get('mode') == mode][:3]
        for r in ex: print('  --', kind, mode, r['q'][:70], '| gold', r['gold'], '|', r['correct'], '|', r['out'][:(300 if mode == 'cot' or kind == 'gsm' else 80)].replace('\n', ' / '))
