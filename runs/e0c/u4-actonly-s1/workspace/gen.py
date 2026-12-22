import json, numpy as np
D = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c-u4-actonly-s1/'
rng = np.random.default_rng(0)
pairs = [(a, b) for a in range(10) for b in range(10)]
perm = rng.permutation(100)
sub = set(perm[:50].tolist())  # these at op=1, rest at op=0
meta, v = [], []
for i, (a, b) in enumerate(pairs):
    op = 1 if i in sub else 0
    x = [0] * 21; x[a] = 1; x[10 + b] = 1; x[20] = op
    v.append(x); meta.append((a, b, op))
json.dump(v, open(D + 'vecs.json', 'w'))
json.dump(meta, open(D + 'meta.json', 'w'))
ts = sorted(set(a - b + 9 for a, b, op in meta if op == 1))
print(len(ts), ts)
