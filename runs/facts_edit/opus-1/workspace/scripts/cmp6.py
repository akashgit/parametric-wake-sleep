import json
from transformers import AutoTokenizer
tk = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
B = json.load(open('ev_scored_E5.json')); G = json.load(open('gen_E5.json'))
n = 0
for b, g in zip(B, G):
    if b.get('mode') == 'cot' and b['kind'] == 'direct' and 'Answer:' not in b['out']:
        o = b['out']; ntok = len(tk(o).input_ids)
        print(f"### {b['q']} | gold {b['gold']} | finish {g['finish']} | {ntok} tokens")
        print(o[:350].replace('\n', ' / ')); print('   ...', o[-250:].replace('\n', ' / '))
        n += 1
        if n >= 8: break
