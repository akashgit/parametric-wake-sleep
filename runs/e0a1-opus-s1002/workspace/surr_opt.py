import json, numpy as np, sys
# Optimize class margin on the offline surrogate (no queries), many restarts; output top-k diverse candidates.
s = int(sys.argv[1]); k = int(sys.argv[2]); model = sys.argv[3]
W, b, U, c = np.load(model, allow_pickle=True)
rng = np.random.default_rng(s)
def f(x): return np.tanh(x @ W + b) @ U + c
def smooth_margin(x, T=0.1):
    l = f(x); o = np.delete(l, s); z = np.exp((o - o.max()) / T)
    return l[s] - (o.max() + T * np.log(z.sum()))
def grad(x):
    a = np.tanh(x @ W + b); l = a @ U + c
    o = np.delete(np.arange(19), s); w = np.exp((l[o] - l[o].max()) / 0.1); w /= w.sum()
    dl = np.zeros(19); dl[s] = 1; dl[o] -= w
    return W @ ((U @ dl) * (1 - a ** 2))
R = float(sys.argv[4]) if len(sys.argv) > 4 else None
if R is not None:  # local mode: start near best observed point for s, stay within R (inf-norm)
    import glob
    pts = []
    for fn in glob.glob('r[0-9]*.json'):
        if fn == 'r1_logits.json': continue
        d = json.load(open(fn)); pts += [(np.array(v), np.array(o['logits'])) for v, o in zip(d['vecs'], d['out'])]
    x0 = max(pts, key=lambda p: p[1][s] - np.max(np.delete(p[1], s)))[0]
    lo = np.maximum(x0 - R, -3); hi = np.minimum(x0 + R, 3)
else:
    lo = -3 * np.ones(16); hi = 3 * np.ones(16)
res = []
for r in range(200):
    x = rng.uniform(lo, hi) if R is None else np.clip(x0 + rng.normal(0, R / 3, 16), lo, hi)
    for t in range(300):
        x = np.clip(x + 0.05 * grad(x), lo, hi)
    l = f(x); m = l[s] - np.max(np.delete(l, s))
    res.append((m, x))
res.sort(key=lambda p: -p[0])
out = []
for m, x in res:
    if all(np.linalg.norm(x - y) > (2 if R is None else R / 2) for y in out):
        out.append(x); print('pred margin', round(m, 2))
    if len(out) == k: break
json.dump([x.tolist() for x in out], open('cand.json', 'w')); json.dump([s] * len(out), open('cand_idx.json', 'w'))
