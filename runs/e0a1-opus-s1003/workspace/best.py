import json, numpy as np
from model import X, Y, margin
lookup = {}; rep = []
for c in range(19):
    ms = np.array([margin(y, c) for y in Y]); i = int(np.argmax(ms))
    lookup[str(c)] = [float(v) for v in X[i]]
    rep.append((c, round(float(ms[i]), 3), round(float(np.abs(X[i]).max()), 2)))
    print(c, 'margin %.3f' % ms[i], 'argmax', int(np.argmax(Y[i])), 'maxabs %.2f' % np.abs(X[i]).max(), 'norm %.2f' % np.linalg.norm(X[i]))
json.dump({'lookup': lookup}, open('answer.json', 'w'))
