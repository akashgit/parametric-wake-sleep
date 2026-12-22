import numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=220)
W0 = np.load('work/W0.npy'); b0 = np.load('work/b0.npy'); W1 = np.load('work/W1.npy'); b1 = np.load('work/b1.npy')
A, Bd = np.meshgrid(range(10), range(10), indexing='ij'); A = A.ravel(); Bd = Bd.ravel()
X = np.zeros((100, 21)); X[np.arange(100), A] = 1; X[np.arange(100), 10 + Bd] = 1
H = np.maximum(X @ W0 + b0, 0)
# period of each unit's input profile
def period(f):
    for p in [2, 3, 4, 5]:
        if np.abs(f[p:] - f[:-p]).max() < 0.25: return p
    return 0
per = [(period(W0[:10, j]), period(W0[10:20, j])) for j in range(64)]
print({j: per[j] for j in range(64)})
def margin(mask, b1s=1.0):
    Lg = H[:, mask] @ W1[mask] + b1s * b1
    t = A + Bd; ok = Lg.argmax(1) == t
    o = Lg.copy(); o[np.arange(100), t] = -1e9
    return ok.mean(), (Lg[np.arange(100), t] - o.max(1)).min()
print('b1', b1)
print('all', margin(np.ones(64, bool)))
ev = np.arange(64) % 2 == 0
print('even idx', margin(ev), 'odd idx', margin(~ev))
print('no b1: all', margin(np.ones(64, bool), 0), 'even', margin(ev, 0), 'odd', margin(~ev, 0))
# per-unit importance: margin when one unit removed
imp = [margin(np.arange(64) != j)[1] for j in range(64)]
print('drop-one margins', np.array(imp))
