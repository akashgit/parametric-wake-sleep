import json, numpy as np, sys, glob
# Probe points on segments between best vectors of classes. usage: interp.py "a,b,t;a,b,t;..."
pts = []
for fn in glob.glob('r[0-9]*.json'):
    if fn == 'r1_logits.json': continue
    d = json.load(open(fn)); pts += [(np.array(v), np.array(o['logits'])) for v, o in zip(d['vecs'], d['out'])]
def best(s): return max(pts, key=lambda p: p[1][s] - np.max(np.delete(p[1], s)))[0]
V = []; I = []
for spec in sys.argv[1].split(';'):
    a, b, t = spec.split(','); a, b, t = int(a), int(b), float(t)
    V.append(((1 - t) * best(a) + t * best(b)).tolist()); I.append(-1)
json.dump(V, open('cand.json', 'w')); json.dump(I, open('cand_idx.json', 'w'))
