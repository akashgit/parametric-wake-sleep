import json, numpy as np
L = [json.loads(l) for l in open('log.jsonl')]
r = np.array([d['logits'] for d in L[:17]])
J = (r[1:] - r[0]).T
lin = L[17:36]
X = []; cls = []
for c in range(19):
    lg = np.array(lin[c]['logits']); s = np.sort(lg)
    if s[-1] - s[-2] >= 1.0: continue
    # runner-up-aware gradient: class c vs top competitors (weighted)
    comp = [k for k in np.argsort(-lg) if k != c][:3]
    g = J[c] - J[comp].mean(0)
    X.append([float(x) for x in 3 * np.sign(g)]); cls.append(c)
json.dump(X, open('p3.json', 'w')); json.dump(cls, open('p3cls.json', 'w')); print(cls)
