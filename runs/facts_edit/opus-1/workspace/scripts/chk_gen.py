import json
for tag in ('E2', 'E1'):
    try:
        g = json.load(open(f'gen_{tag}.json'))
        print(tag, len(g), list(g[0].keys()), max(int(x.get('tokens', 0)) for x in g), sum(x['finish'] == 'length' for x in g), sum(1 for x in g if '<think>' in x['text'] or '</think>' in x['text']))
    except Exception as e: print(tag, e)
