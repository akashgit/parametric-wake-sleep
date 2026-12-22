import json, numpy as np, sys
# Build finite-difference probes around anchor = scale * best point, for given classes.
# usage: fd.py scale step cls1,cls2,... results...
scale, step = float(sys.argv[1]), float(sys.argv[2])
classes = [int(c) for c in sys.argv[3].split(',')]
pts = []
for fn in sys.argv[4:]:
    d = json.load(open(fn))
    for v, o in zip(d['vecs'], d['out']):
        pts.append((np.array(v), np.array(o['logits'])))
def marg(l, s): return l[s] - np.max(np.delete(l, s))
V = []; I = []
for s in classes:
    bx = max(pts, key=lambda p: marg(p[1], s))[0]
    x0 = np.clip(bx * scale, -3, 3)
    V.append(x0.tolist()); I.append(s)
    for i in range(16):
        x = x0.copy()
        x[i] += step if x[i] + step <= 3 else -step
        V.append(x.tolist()); I.append(s)
json.dump(V, open('cand.json', 'w')); json.dump(I, open('cand_idx.json', 'w'))
print(len(V))
