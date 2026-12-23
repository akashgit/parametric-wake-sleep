TAGS = ['E3']
exec(open('score_eval.py').read())
import json
R = json.load(open('ev_scored_E3.json'))
seen = {}
for r in R:
    key = (r['kind'], r.get('mode'))
    if r.get('mode') == 'cot' and seen.get(key, 0) < 2:
        seen[key] = seen.get(key, 0) + 1
        print('Q:', r['q'], '| GOLD:', r['gold'], r['correct']); print(r['out'][:900]); print('=======')
print('think-tag outputs:', sum(1 for r in R if '<think>' in r['out'] or '</think>' in r['out']))
