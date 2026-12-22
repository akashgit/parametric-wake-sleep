import json, numpy as np
L = [json.loads(l) for l in open('log.jsonl')]
lin = [np.array(d['vec']) for d in L[17:36]]
sg = [np.array(d['vec']) for d in L[36:49]]
cls = json.load(open('p3cls.json'))
X = []; tags = []
for c, s in zip(cls, sg):
    X.append(0.5 * lin[c] + 0.5 * s); tags.append(c)
    X.append(np.clip(1.3 * lin[c], -3, 3)); tags.append(c)
json.dump([[float(v) for v in x] for x in X], open('p4.json', 'w')); json.dump(tags, open('p4cls.json', 'w'))
