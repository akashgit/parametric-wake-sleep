import json, numpy as np
rng = np.random.default_rng(0)
v = rng.normal(size=21)
X = []
for s in [10, -10]:
    x0 = s * v; X.append(x0.tolist())
    for i in range(21):
        x = x0.copy(); x[i] += 0.5; X.append(x.tolist())
json.dump(X, open('p1.json', 'w'))
