import numpy as np, json
exec(open('design.py').read().split("G = np.maximum")[0])
G = np.maximum(maxpre, 0) + 1.0
Wc = np.zeros((21, 64)); Wc[:10] = A; Wc[10:20] = B[::-1]; Wc[20] = G; bc = b0 - G
Hadd = np.maximum(X[:100] @ W0 + b0, 0)
# a-priori importance of each unit to B's output: mean activation * ||W1 row||
imp = Hadd.mean(0) * np.linalg.norm(W1, axis=1)
order = np.argsort(imp); print('least important units', order[:5], imp[order[:5]])
Ln = Hadd @ W1
print('B without b1 still correct on add?', (Ln.argmax(1) == tgt[:100]).mean(), 'b1 range', np.ptp(b1))
drop = order[0]; keep = [j for j in range(64) if j != drop]
for S in (3, 5):
    Wn = np.c_[W0, Wc[:, keep], np.eye(21)[20][:, None]]; bn = np.r_[b0, bc[keep], 0.0]
    W1n = np.r_[W1, S * W1[keep], (S * b1)[None]]
    print('S', S, 'drop', drop, run(Wn, bn, W1n, b1))
# also: what does B's op=1 output give without edit (sanity: equals add)
