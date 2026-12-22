import numpy as np
from data import load
X, Y = load()
Yc = Y - Y.mean(1, keepdims=True)
am = Y.argmax(1)
print("mean centered logit at distance k from argmax:")
for k in range(1, 10):
    v = []
    for y, c in zip(Yc, am):
        for s in (-k, k):
            if 0 <= c + s < 19: v.append(y[c + s])
    print(k, round(np.mean(v), 3))
C = np.corrcoef(Yc.T)
print("class-class logit correlation by index distance:", [round(np.mean(np.diag(C, k)), 3) for k in range(1, 10)])
