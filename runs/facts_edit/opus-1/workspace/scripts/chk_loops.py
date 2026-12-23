import json
M = json.load(open('ev_meta.json'))
for t in ('BASE', 'E1', 'E2', 'E3', 'E4', 'E5'):
    G = json.load(open(f'gen_{t}.json'))
    cot = [(m, g) for m, g in zip(M, G) if m.get('mode') == 'cot']
    print(t, 'cot length-capped', sum(g['finish'] == 'length' for m, g in cot), 'of', len(cot),
          '| with Answer:', sum('Answer:' in g['text'] for m, g in cot),
          '| gsm length-capped', sum(g['finish'] == 'length' for m, g in zip(M, G) if m['kind'] == 'gsm'))
