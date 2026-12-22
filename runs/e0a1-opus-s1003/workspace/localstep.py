import json, numpy as np
from model import optimize, margin
L = [json.loads(l) for l in open('log.jsonl')]
import sys
CLS = json.loads(sys.argv[1]); DELTAS = json.loads(sys.argv[2])
meta = json.load(open('p7meta.json'))
lj = [d for d in L if d['tag'] == 'ljac'][-len(meta):]
allX = np.array([d['vec'] for d in L]); allY = np.array([d['logits'] for d in L])
out = []
for c in CLS:
    rows = [(m, d) for m, d in zip(meta, lj) if m[0] == c]
    x1 = np.array(rows[0][1]['vec']); i0, s0 = rows[0][0][1], rows[0][0][2]
    x0 = x1.copy(); x0[i0] -= s0
    y0 = allY[np.argmin(np.sum((allX - x0) ** 2, 1))]
    J = np.zeros((19, 16))
    for (cc, i, s), d in rows:
        J[:, i] = (np.array(d['logits']) - y0) / s
    b = y0 - J @ x0
    print(c, 'margin at x0 %.3f' % margin(y0, c), 'top', np.argsort(-y0)[:3])
    for delta in DELTAS:
        x = optimize(J, b, c, x0, delta)
        print('  delta', delta, 'predicted %.3f' % margin(J @ x + b, c))
        out.append([float(v) for v in x.round(3)])
json.dump(out, open('p8.json', 'w'))
