import numpy as np, torch
from data import load
from fit import train
X, Y = load()
rng = np.random.default_rng(0); idx = rng.permutation(len(X)); k = len(X) // 5
te, tr = idx[:k], idx[k:]
for frac in (0.5, 1.0):
    trs = tr[: int(len(tr) * frac)]
    for act, H, wd in [("tanh", 32, 1e-3), ("tanh", 64, 1e-3), ("tanh", 64, 1e-2), ("tanh", 128, 1e-2), ("gelu", 64, 1e-3)]:
        m = train(X[trs], Y[trs], act, H, 1, steps=3000, wd=wd)
        with torch.no_grad():
            p = m(torch.tensor(X, dtype=torch.float32)).numpy()
        rmse = lambda a: np.sqrt(((p[a] - Y[a]) ** 2).mean())
        acc = (p[te].argmax(1) == Y[te].argmax(1)).mean()
        print(frac, act, H, wd, "train %.4f test %.4f acc %.2f" % (rmse(trs), rmse(te), acc), flush=True)
