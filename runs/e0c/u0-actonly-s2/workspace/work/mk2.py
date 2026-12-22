import json, numpy as np
rng = np.random.default_rng(0)
X = rng.normal(0, 1.0, (80, 21)); X[:, 20] = 0
json.dump(X.tolist(), open('work/p2.json', 'w'))
