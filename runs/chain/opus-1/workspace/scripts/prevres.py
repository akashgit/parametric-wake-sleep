import json, os, collections
d = os.path.expanduser('~/wsp/opagent/')
for g, r in [('g22.json', 'gen_g22_base.json'), ('g22.json', 'gen_g22_v6.json'), ('g19.json', 'gen_g19_v6.json')]:
    it = json.load(open(d + g)); res = json.load(open(d + r))
    acc = collections.defaultdict(list)
    for i, x in zip(it, res):
        if i.get('answer') is not None:
            acc[i['k']].append(bool(x.get('correct')))
    print(r, {k: f"{sum(v)/len(v):.2f}({len(v)})" for k, v in acc.items()})
it = json.load(open(d + 'g22.json')); res = json.load(open(d + 'gen_g22_v6.json'))
for i, x in list(zip(it, res))[:6] + list(zip(it, res))[160:166]:
    print(repr(i['prompt'][:80]), '->', repr(x['text'][:150]))
for f in sorted(os.listdir(os.path.expanduser('~/wsp/final'))):
    if f.endswith('.sum'):
        print(f, open(os.path.expanduser('~/wsp/final/' + f)).read()[:300])
