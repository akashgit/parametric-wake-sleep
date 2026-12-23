# Score ev2 generations. wrapper sets TAGS (gen_{tag}.json produced on ev2.json)
import json, sys
sys.path.insert(0, '.')
from common import *
from collections import defaultdict
from transformers import AutoTokenizer
tk = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
meta = json.load(open('ev2_meta.json'))
for tag in TAGS:
    out = json.load(open(f'gen_{tag}.json')); agg = defaultdict(list); rows = []; capped = 0
    for it, o in zip(meta, out):
        txt = o['text']
        if it['mode'] == 'cot':
            capped += o['finish'] == 'length'
            ids = tk(txt).input_ids
            if len(ids) > 384: txt = tk.decode(ids[:384])
        else:
            ids = tk(txt).input_ids
            if len(ids) > 32: txt = tk.decode(ids[:32])
        c = hit(it['gold'], final_part(it['mode'], txt)); rows.append(dict(it, out=o['text'], correct=c))
        agg[(it['kind'], it['mode'])].append(c); agg[(it['kind'], it['mode'], it.get('rel', ''))].append(c)
        if 'covered' in it: agg[(it['kind'], it['mode'], 'covered' if it['covered'] else 'uncovered')].append(c)
    print('=====', tag, '| cot length-capped', capped, 'of', sum(1 for it in meta if it['mode'] == 'cot'))
    for k, v in sorted(agg.items()): print(' ', '/'.join(x for x in k if x), len(v), round(sum(v) / len(v), 3))
    json.dump(rows, open(f'ev2_scored_{tag}.json', 'w'))
