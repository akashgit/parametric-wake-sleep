import json, numpy as np
V = [np.zeros(16).tolist()]
for s in [2, -2]:
    for i in range(16):
        v = np.zeros(16); v[i] = s; V.append(v.tolist())
json.dump(V, open('p1.json', 'w'))
