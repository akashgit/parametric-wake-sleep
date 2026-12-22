import numpy as np, torch
from data import load
from fit import train
X, Y = load()
rng = np.random.default_rng(0); idx = rng.permutation(len(X)); k = len(X) // 5
te, tr = idx[:k], idx[k:]
for act, H, L, wd, steps in [("tanh", 8, 1, 0, 8000), ("tanh", 24, 1, 0, 8000), ("tanh", 48, 1, 0, 8000),
                             ("tanh", 32, 2, 1e-4, 6000), ("tanh", 128, 2, 1e-4, 6000), ("tanh", 256, 1, 1e-4, 6000)]:
    m = train(X[tr], Y[tr], act, H, L, steps=steps, wd=wd)
    with torch.no_grad():
        p = m(torch.tensor(X, dtype=torch.float32)).numpy()
    rmse = lambda a: np.sqrt(((p[a] - Y[a]) ** 2).mean())
    acc = (p[te].argmax(1) == Y[te].argmax(1)).mean()
    print(act, H, L, wd, "train %.4f test %.4f acc %.2f" % (rmse(tr), rmse(te), acc), flush=True)
