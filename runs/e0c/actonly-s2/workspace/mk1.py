import json
V = [[0.0] * 21]
for i in range(21):
    for s in [100, 200, -100, -200]:
        v = [0.0] * 21; v[i] = s; V.append(v)
for a in range(10):
    for b in range(10):
        v = [0.0] * 21; v[a] = 1; v[10 + b] = 1; V.append(v)
json.dump(V, open('p1.json', 'w'))
print(len(V))
