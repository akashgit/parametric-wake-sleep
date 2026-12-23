import json
from collections import Counter
from transformers import AutoTokenizer
tk = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
B = json.load(open('ev_scored_E3.json'))
c = Counter(); ex = []
for b in B:
    if b['kind'] == 'direct' and b.get('mode') == 'latent' and not b['correct']:
        o = b['out'].strip(); g = b['gold']
        if '<think>' in o: k = 'think'
        else:
            gi = tk(g).input_ids; oi = tk(o).input_ids
            if oi[:1] != gi[:1]: k = 'first-token wrong'
            else:
                j = next((i for i in range(min(len(gi), len(oi))) if gi[i] != oi[i]), min(len(gi), len(oi)))
                k = f'diverges at token {j}/{len(gi)}'
        c[(b['rel'], k if not k.startswith('div') else 'continuation')] += 1
        if len(ex) < 30: ex.append((b['rel'], k, g, o[:60]))
for k, v in sorted(c.items()): print(k, v)
for e in ex: print(e)
