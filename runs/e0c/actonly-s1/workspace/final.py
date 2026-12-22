import numpy as np, json
exec(open('design.py').read().split('for k in')[0])
k = 4
w_in, bn, w_out = build(k)
# measured old logits on add pairs (op row of W0 is 0, so old part at op=1 is identical)
L0 = np.array([r['logits'] for r in json.load(open('r2.json'))['outputs']])
Hn1 = np.maximum(X(1) @ w_in.T + bn, 0)
Ls = L0 + Hn1 @ w_out
m = margin(Ls, A_ - B_ + 9)
print('sub acc (measured old part)', np.mean(Ls.argmax(1) == A_ - B_ + 9), 'min margin', m.min(), 'at pair', divmod(int(m.argmin()), 10))
print('add acc measured', np.mean(L0.argmax(1) == A_ + B_), 'min margin', margin(L0, A_ + B_).min(), 'at', divmod(int(margin(L0, A_+B_).argmin()), 10))
r = lambda a: np.round(a, 5).tolist()
json.dump({'add_units': {'w_in': r(w_in), 'b': r(bn), 'w_out': r(w_out)}}, open('patch.json', 'w'))
