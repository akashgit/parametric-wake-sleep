import json
A = {t: json.load(open(f'ev_scored_{t}.json')) for t in ('E2', 'E3', 'E4')}
for i, r in enumerate(A['E4']):
    if r['kind'] == 'newdoc' and not all(A[t][i]['correct'] for t in A):
        print(r['q'][:50], '| gold', r['gold'], '|', ' | '.join(f"{t}:{A[t][i]['correct']}:{A[t][i]['out'][:50]!r}" for t in A))
for i, r in enumerate(A['E4']):
    if r['kind'] == 'gsm' and not all(A[t][i]['correct'] for t in A):
        print('GSM', r['gold'], ' | '.join(f"{t}:{A[t][i]['correct']}:{A[t][i]['out'][-80:]!r}" for t in A))
