import json, numpy as np
r = np.array(json.load(open('r1.json')))
V = [[0.0] * 16] + [list(np.eye(16)[i]) for i in range(16)]
with open('log.jsonl', 'w') as f:
    for v, l in zip(V, r):
        f.write(json.dumps({'tag': 'basis', 'vec': v, 'logits': list(l)}) + '\n')
J = (r[1:] - r[0]).T  # 19x16
U, S, Vt = np.linalg.svd(J); print('sing', S.round(2))
X = []
for c in range(19):
    g = J[c] - J.mean(0)
    X.append([float(x) for x in (3 * g / np.abs(g).max()).round(3)])
json.dump(X, open('p2.json', 'w'))
