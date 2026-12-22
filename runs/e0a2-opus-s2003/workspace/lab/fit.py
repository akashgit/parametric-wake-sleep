"""Fit surrogate MLPs to (x, logits). python3 fit.py act hidden [layers] -> CV error report"""
import sys, numpy as np, torch
from data import load
torch.manual_seed(0)

def make(act, H, layers=1):
    A = {"tanh": torch.nn.Tanh, "relu": torch.nn.ReLU, "gelu": torch.nn.GELU}[act]
    mods, d = [], 32
    for _ in range(layers):
        mods += [torch.nn.Linear(d, H), A()]; d = H
    mods += [torch.nn.Linear(d, 19)]
    return torch.nn.Sequential(*mods)

def train(X, Y, act, H, layers=1, steps=4000, wd=1e-5, seed=0):
    torch.manual_seed(seed)
    m = make(act, H, layers)
    X = torch.tensor(X, dtype=torch.float32); Y = torch.tensor(Y, dtype=torch.float32)
    opt = torch.optim.Adam(m.parameters(), lr=3e-3, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    for _ in range(steps):
        opt.zero_grad(); loss = ((m(X) - Y) ** 2).mean(); loss.backward(); opt.step(); sched.step()
    return m

if __name__ == "__main__":
    act, H = sys.argv[1], int(sys.argv[2]); layers = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    X, Y = load()
    rng = np.random.default_rng(0); idx = rng.permutation(len(X)); k = len(X) // 5
    te, tr = idx[:k], idx[k:]
    m = train(X[tr], Y[tr], act, H, layers)
    with torch.no_grad():
        p = m(torch.tensor(X, dtype=torch.float32)).numpy()
    rmse = lambda a: np.sqrt(((p[a] - Y[a]) ** 2).mean())
    acc = (p[te].argmax(1) == Y[te].argmax(1)).mean()
    print(act, H, layers, "train %.4f test %.4f  test-argmax-acc %.2f  Ystd %.3f" % (rmse(tr), rmse(te), acc, Y.std()))
