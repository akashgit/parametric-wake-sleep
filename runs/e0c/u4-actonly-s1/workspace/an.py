import json, numpy as np
D = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c-u4-actonly-s1/'
out = json.load(open(D + 'out.json'))['outputs']
meta = json.load(open(D + 'meta.json'))
H = np.array([o['hidden'] for o in out]); L = np.array([o['logits'] for o in out])
M = np.array(meta)
a, b, op = M[:, 0], M[:, 1], M[:, 2]
z, o = op == 0, op == 1
print('op0 acc', np.mean(L[z].argmax(1) == (a + b)[z]))
Lz = L[z]; s = (a + b)[z]
marg = Lz[np.arange(len(s)), s] - np.where(np.eye(19)[s] > 0, -1e9, Lz).max(1)
print('op0 min margin', marg.min())
print('op1 B argmax vs a+b:', np.mean(L[o].argmax(1) == (a + b)[o]), ' vs a-b+9:', np.mean(L[o].argmax(1) == (a - b + 9)[o]))
print('logit range op0', L[z].min(), L[z].max(), ' op1', L[o].min(), L[o].max())
# worst push-back for quadratic construction: max_c (L_c - L_t - s*(c-t)^2) <0 needed
t = (a - b + 9)[o]; Lo = L[o]
c = np.arange(19)
need = []
for i in range(len(t)):
    d = Lo[i] - Lo[i, t[i]]
    k = (c - t[i]) ** 2
    mask = k > 0
    need.append((d[mask] / k[mask]).max())
need = np.array(need)
print('required s > ', need.max())
# hidden unit analysis op0
Hz = H[z]; az, bz = a[z], b[z]
dead = np.where(Hz.max(0) < 1e-3)[0]
print('dead at op0 (on sampled):', dead.tolist())
for j in range(64):
    if j in dead: continue
    act = Hz[:, j] > 1e-3
    # correlate with a, b, sum
    ca = np.corrcoef(Hz[:, j], az)[0, 1]; cb = np.corrcoef(Hz[:, j], bz)[0, 1]; cs = np.corrcoef(Hz[:, j], az + bz)[0, 1]
    # check threshold on sum
    ss = az + bz
    thr = None
    for k in range(0, 19):
        if np.all(act == (ss >= k)): thr = ('>=', k)
        if np.all(act == (ss <= k)): thr = ('<=', k)
    print(j, f'frac_on={act.mean():.2f} corr a={ca:+.2f} b={cb:+.2f} sum={cs:+.2f}', thr)
np.save(D + 'H.npy', H); np.save(D + 'L.npy', L)
