import json
from math_verify import parse
items = json.load(open('gsmT.json')); r = json.load(open('gen_baseG.json'))
k = 0
for it, x in zip(items, r):
    if not x['correct'] and x['finish'] == 'stop':
        print('GOLD', it['answer'], '| PRED tail', repr(x['text'][-150:]), parse(x['text']))
        k += 1
        if k > 12: break
