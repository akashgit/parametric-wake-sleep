import json, numpy as np, sys
np.set_printoptions(precision=2, suppress=True, linewidth=200)
pts = []
for fn in sys.argv[1:]:
    d = json.load(open(fn))
    for s, v, o in zip(d['idx'], d['vecs'], d['out']):
        pts.append((s, np.array(v), np.array(o['logits'])))
def marg(l, s): return l[s] - np.max(np.delete(l, s))
for s in range(19):
    b = max(pts, key=lambda p: marg(p[2], s))
    l = b[2]; order = np.argsort(-l)[:4]
    print(s, 'm=%.2f' % marg(l, s), 'top', order, l[order], 'sat', int(np.sum(np.abs(b[1]) > 2.95)), '|x|=%.1f' % np.linalg.norm(b[1]))
