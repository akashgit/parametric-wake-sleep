import json, numpy as np
D = '/Users/USER/frontier-math/wake-sleep/workspaces/e0c-u4-actonly-s1/'
H = np.load(D + 'H.npy'); L = np.load(D + 'L.npy')
M = np.array(json.load(open(D + 'meta.json'))); a, b, op = M.T
s = 40.0
c = np.arange(19)
# unit 1: u1 = ReLU(a - b - 9.5 + 18.5*op)  -> 0 at op=0, = a-b+9 = t at op=1
w1 = [float(i) for i in range(10)] + [float(-j) for j in range(10)] + [18.5]
# unit 2: u2 = ReLU(op) -> 0 at op=0, 1 at op=1
w2 = [0.0] * 20 + [1.0]
patch = {"add_units": {"w_in": [w1, w2], "b": [-9.5, 0.0],
                       "w_out": [(2 * s * c).tolist(), (-s * c ** 2).tolist()]}}
json.dump(patch, open(D + 'patch.json', 'w'))

def new_logits(ai, bi, oi):
    x = np.zeros(21); x[ai] = 1; x[10 + bi] = 1; x[20] = oi
    u = np.maximum(0, np.array([np.dot(w1, x) - 9.5, np.dot(w2, x)]))
    return u[0] * np.array(patch['add_units']['w_out'][0]) + u[1] * np.array(patch['add_units']['w_out'][1])

def margin(Lrow, t):
    return Lrow[t] - np.delete(Lrow, t).max()

m_sub, m_add, m_proxy = [], [], []
for i in range(len(M)):
    ai, bi, oi = a[i], b[i], op[i]
    Lf = L[i] + new_logits(ai, bi, oi)
    if oi == 1: m_sub.append(margin(Lf, ai - bi + 9))
    else:
        m_add.append(margin(Lf, ai + bi))
        # proxy for unseen op=1 pair (ai,bi): B's op0 logits + new units at op=1
        m_proxy.append(margin(L[i] + new_logits(ai, bi, 1), ai - bi + 9))
print('add (probed 50) min margin', min(m_add), 'all correct', min(m_add) > 0)
print('sub (probed 50) min margin', min(m_sub))
print('sub (proxy for other 50) min margin', min(m_proxy))
print('worst-case bound: s - max per-sample logit gap =', s - (L.max(1) - L.min(1)).max())
