import numpy as np, json
e = json.load(open('edited.json'))
W0, b0, W1, b1 = [np.array(e[k]) for k in ('W0', 'b0', 'W1', 'b1')]
assert W0.shape == (21, 64) and W1.shape == (64, 19)
for op in (0, 1):
    X, Y = [], []
    for a in range(10):
        for b in range(10):
            x = np.zeros(21); x[a] = 1; x[10 + b] = 1; x[20] = op
            X.append(x); Y.append(a + b if op == 0 else a - b + 9)
    X, Y = np.array(X), np.array(Y)
    L = np.maximum(X @ W0 + b0, 0) @ W1 + b1
    t = L[np.arange(100), Y]; o = L.copy(); o[np.arange(100), Y] = -1e9
    m = t - o.max(1)
    print('op', op, 'acc', (L.argmax(1) == Y).mean(), 'min margin', m.min().round(3))
