# wrapper sets TAG
TAGS = [TAG]
exec(open('score_eval.py').read())
import json
R = json.load(open(f'ev_scored_{TAG}.json'))
seen = {}
for r in R:
    key = (r['kind'], r.get('mode'))
    if r.get('mode') == 'cot' and seen.get(key, 0) < 2:
        seen[key] = seen.get(key, 0) + 1
        print('Q:', r['q'], '| GOLD:', r['gold'], r['correct']); print(r['out'][:700]); print('=======')
print('think-tag outputs:', sum(1 for r in R if '<think>' in r['out'] or '</think>' in r['out']))
print('cot outputs with Answer:', sum(1 for r in R if r.get('mode') == 'cot' and 'Answer:' in r['out']), 'of', sum(1 for r in R if r.get('mode') == 'cot'))
