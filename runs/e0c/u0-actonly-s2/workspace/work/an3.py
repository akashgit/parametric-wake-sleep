import numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=220)
W0 = np.load('work/W0.npy'); b0 = np.load('work/b0.npy'); W1 = np.load('work/W1.npy'); b1 = np.load('work/b1.npy')
def X(op):
    xs = []
    for a in range(10):
        for b in range(10):
            x = np.zeros(21); x[a] = 1; x[10 + b] = 1; x[20] = op; xs.append(x)
    return np.array(xs)
A, Bd = np.meshgrid(range(10), range(10), indexing='ij'); A = A.ravel(); Bd = Bd.ravel()
P = X(0) @ W0 + b0; H = np.maximum(P, 0); Lg = H @ W1 + b1
print('add acc', (Lg.argmax(1) == A + Bd).mean())
s = np.sort(Lg, 1); print('min margin', (Lg[np.arange(100), A + Bd] - np.where(Lg.argmax(1)==A+Bd, s[:, -2], s[:, -1])).min())
U = W0[:10]; V = W0[10:20]
# how linear is u_j(a), v_j(b)? and are u and v the same function?
for j in range(64):
    u = U[:, j]; v = V[:, j]
    cu = np.corrcoef(u, np.arange(10))[0, 1]; cv = np.corrcoef(v, np.arange(10))[0, 1]
    act = (P[:, j] > 0).mean()
    print(j, 'u', u, '| v', v, f'| b0 {b0[j]:.2f} lin {cu:.2f} {cv:.2f} act {act:.2f} |u-v| {np.abs(u-v).max():.2f}')
