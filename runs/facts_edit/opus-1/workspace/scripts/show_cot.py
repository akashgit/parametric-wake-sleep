import json
R = json.load(open('ev_scored_E2.json'))
seen = {}
for r in R:
    key = (r['kind'], r.get('mode'))
    if r.get('mode') == 'cot' and seen.get(key, 0) < 3:
        seen[key] = seen.get(key, 0) + 1
        print('Q:', r['q']); print('GOLD:', r['gold'], r['correct']); print(r['out'][:700]); print('=======')
# also with-doc teacher CoT examples from p2
P = json.load(open('p2_scored.json'))
print(type(P), (list(P.keys())[:5] if isinstance(P, dict) else len(P)))
it = P if isinstance(P, list) else P.get('rows', [])
for r in it[:3]: print({k: (str(v)[:500]) for k, v in r.items()})
