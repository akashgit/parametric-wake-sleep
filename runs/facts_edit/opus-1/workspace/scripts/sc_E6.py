TAGS = ['E6']
exec(open('score_eval.py').read())
import json
M = json.load(open('ev_meta.json')); G = json.load(open('gen_E6.json'))
cot = [(m, g) for m, g in zip(M, G) if m.get('mode') == 'cot']
print('cot length-capped', sum(g['finish'] == 'length' for m, g in cot), 'of', len(cot), '| with Answer:', sum('Answer:' in g['text'] for m, g in cot))
