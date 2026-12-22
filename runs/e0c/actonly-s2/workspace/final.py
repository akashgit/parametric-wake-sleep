import numpy as np, json, sys
exec(open('design.py').read().split("G = np.maximum")[0])
G = np.round(np.maximum(maxpre, 0) + 1.0, 4)
S = 5.0
# 64 new units: copy of B's unit j with b-weights reversed (b -> 9-b), active only when op=1
Wc = np.zeros((21, 64)); Wc[:10] = A; Wc[10:20] = B[::-1]; Wc[20] = G; bc = b0 - G
Woc = S * W1
print('final sim:', run(np.c_[W0, Wc], np.r_[b0, bc], np.r_[W1, Woc], b1))
# robustness: worst-case logit error from W1 identification error (~1e-4/entry)
Hc = np.maximum(X[100:] @ Wc + bc, 0)
print('max sum|h| copy', np.abs(Hc).sum(1).max(), '-> logit err bound ~', np.abs(Hc).sum(1).max() * S * 1e-4 * 2)
patch = {"add_units": {"w_in": Wc.T.tolist(), "b": bc.tolist(), "w_out": Woc.tolist()}}
json.dump(patch, open('patch.json', 'w'))
# held-out check vectors
rng = np.random.default_rng(0); V = rng.normal(0, 1, (10, 21))
json.dump(V.tolist(), open('p2.json', 'w'))
np.save('p2.npy', V)
