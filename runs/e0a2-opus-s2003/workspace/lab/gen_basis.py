import json
V = []
for i in range(32):
    for s in (1.5, -1.5):
        v = [0.0] * 32
        v[i] = s
        V.append(v)
json.dump(V, open("lab/basis.json", "w"))
