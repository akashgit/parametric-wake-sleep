import json
V = [[0.0] * 21]
for k in range(21):
    for c in [100, 200, -100, -200]:
        v = [0.0] * 21
        v[k] = c
        V.append(v)
json.dump(V, open('work/p1.json', 'w'))
