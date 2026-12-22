import numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=200)
W0 = np.load('W0.npy'); b0 = np.load('b0.npy'); W1 = np.load('W1.npy'); b1 = np.load('b1.npy')
def X(op):
    out = []
    for a in range(10):
        for b in range(10):
            x = np.zeros(21); x[a] = 1; x[10+b] = 1; x[20] = op; out.append(x)
    return np.array(out)
A_, B_ = np.meshgrid(range(10), range(10), indexing='ij'); A_ = A_.ravel(); B_ = B_.ravel()
def fwd(Xm): H = np.maximum(Xm @ W0 + b0, 0); return H, H @ W1 + b1
def margin(L, t):
    c = L[np.arange(len(t)), t]; L2 = L.copy(); L2[np.arange(len(t)), t] = -1e9
    return c - L2.max(1)
H0, L0 = fwd(X(0)); print('add margin min', margin(L0, A_+B_).min())
H1, L1 = fwd(X(1)); print('op=1 currently predicts (rows a, cols b):'); print(L1.argmax(1).reshape(10, 10))
print('op row of W0:', W0[20])
# structure: a-rows vs b-rows
Aw = W0[:10]; Bw = W0[10:20]
print('corr(A_j, B_j) per unit:', np.array([np.corrcoef(Aw[:, j], Bw[:, j])[0, 1] for j in range(64)]))
# does each unit depend only on a+b? pre-activation as function of (a,b): check A_j[a]+B_j[b] vs best f(a+b)
Z = X(0) @ W0 + b0
sumdep = []
for j in range(64):
    s = A_+B_; zz = Z[:, j]; fit = np.array([zz[s == k].mean() for k in range(19)])[s]
    sumdep.append(np.abs(zz - fit).max() / (np.abs(zz).max() + 1e-9))
print('relative deviation from pure f(a+b) per unit:', np.array(sumdep))
# linearity in digit: fit A_j[a] ~ alpha*a + c
for name, M in [('A', Aw), ('B', Bw)]:
    sl = np.polyfit(np.arange(10), M, 1)[0]
    print(name, 'slope per unit:', sl)
