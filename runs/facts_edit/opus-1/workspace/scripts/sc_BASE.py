TAGS = ['BASE']
exec(open('score_eval.py').read())
import json
R = json.load(open('ev_scored_BASE.json'))
print('cot outputs with Answer:', sum(1 for r in R if r.get('mode') == 'cot' and 'Answer:' in r['out']), 'of', sum(1 for r in R if r.get('mode') == 'cot'))
G = json.load(open('gen_BASE.json')); print('length-capped cot', sum(1 for r, g in zip(R, G) if r.get('mode') == 'cot' and g['finish'] == 'length'))
for t in ('E3', 'E4', 'E5'):
    G = json.load(open(f'gen_{t}.json')); print(t, 'length-capped cot', sum(1 for r, g in zip(R, G) if r.get('mode') == 'cot' and g['finish'] == 'length'))
