import numpy as np, json
W0 = np.load('W0.npy'); b0 = np.load('b0.npy'); W1 = np.load('W1.npy'); b1 = np.load('b1.npy')
A_, B_ = np.meshgrid(range(10), range(10), indexing='ij'); A_ = A_.ravel(); B_ = B_.ravel()
def X(op):
    x = np.zeros((100, 21)); x[np.arange(100), A_] = 1; x[np.arange(100), 10+B_] = 1; x[:, 20] = op; return x
def margin(L, t):
    c = L[np.arange(len(t)), t]; L2 = L.copy(); L2[np.arange(len(t)), t] = -1e9
    return c - L2.max(1)
Zmax = (X(0) @ W0 + b0).max(); print('max old pre-activation on onehot inputs', Zmax)
M = 50.0
def build(k):
    w_in = np.zeros((64, 21))
    w_in[:, :10] = W0[:10].T                 # same a-wiring
    w_in[:, 10:20] = W0[10:20][::-1].T       # b-wiring mirrored: input b uses old row of digit 9-b
    w_in[:, 20] = M                          # gate on op
    bn = b0 - M
    w_out = k * W1                           # same readout, scaled by k
    return w_in, bn, w_out
def fwd(Xm, w_in, bn, w_out):
    H = np.maximum(Xm @ W0 + b0, 0); Hn = np.maximum(Xm @ w_in.T + bn, 0)
    return H @ W1 + b1 + Hn @ w_out, Hn
for k in [1, 2, 3, 4, 6, 8]:
    p = build(k)
    La, Hn0 = fwd(X(0), *p); Ls, _ = fwd(X(1), *p)
    print(f'k={k}: add acc {np.mean(La.argmax(1)==A_+B_)} min margin {margin(La,A_+B_).min():.3f} | new units max act at op=0 {Hn0.max()} | sub acc {np.mean(Ls.argmax(1)==A_-B_+9)} min margin {margin(Ls,A_-B_+9).min():.3f}')
