import numpy as np, torch
from data import load
from fit import train
X, Y = load()
rng = np.random.default_rng(0); idx = rng.permutation(len(X)); k = len(X) // 5
te, tr = idx[:k], idx[k:]
for act, H, L in [("tanh", 16, 1), ("tanh", 32, 1), ("tanh", 64, 1), ("tanh", 128, 1),
                  ("relu", 32, 1), ("relu", 64, 1), ("relu", 128, 1), ("relu", 64, 2), ("tanh", 64, 2)]:
    m = train(X[tr], Y[tr], act, H, L, steps=3000)
    with torch.no_grad():
        p = m(torch.tensor(X, dtype=torch.float32)).numpy()
    rmse = lambda a: np.sqrt(((p[a] - Y[a]) ** 2).mean())
    acc = (p[te].argmax(1) == Y[te].argmax(1)).mean()
    print(act, H, L, "train %.4f test %.4f acc %.2f Ystd %.3f" % (rmse(tr), rmse(te), acc, Y.std()), flush=True)
