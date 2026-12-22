import json, numpy as np, sys
from model import X, Y, best_point
classes = json.loads(sys.argv[1]); h = 0.3
out = []; meta = []
for c in classes:
    x0, m0 = best_point(c)
    for i in range(16):
        s = -h if x0[i] > 3 - h else h
        x = x0.copy(); x[i] += s
        out.append([float(v) for v in x.round(4)]); meta.append([c, i, s])
json.dump(out, open('p7.json', 'w')); json.dump(meta, open('p7meta.json', 'w'))
