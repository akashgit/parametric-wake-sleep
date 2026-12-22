import json, numpy as np, torch
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(32)
T = 248072
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float()
D = np.load('read_loopgood.npz'); H = D['L23']; lens = D['lens']; off = np.concatenate([[0], np.cumsum(lens)])
meta = json.load(open('read_meta.json'))
X = {0: [], 1: []}; grp = {0: [], 1: []}; GAP = {0: [], 1: []}
for ti, m in enumerate(meta):
    P = m['prompt_len']; k = 1 if m['kind'] == 'loop' else 0
    st = P - 1 + (300 if k else 0)
    idx = np.arange(off[ti] + st, off[ti + 1] - 1, 2)
    h = torch.tensor(H[idx].astype(np.float32))
    X[k].append(h); grp[k] += [ti] * len(idx)
for k in X: X[k] = torch.cat(X[k]); grp[k] = np.array(grp[k])
print('n good', len(X[0]), 'n loop', len(X[1]))
# T logit gap (vs max) everywhere
for k in (0, 1):
    z = X[k][::5] @ W.T
    gap = (z[:, T] - z.max(-1).values)
    print('kind', k, 'T logit gap quantiles (5,50,95,99,99.9)', [round(float(np.quantile(gap.numpy(), q)), 2) for q in (.05, .5, .95, .99, .999)])
# split by text for held-out
texts_ids = sorted(set(grp[0]) | set(grp[1])); rng = np.random.RandomState(0); tr = set(rng.choice(texts_ids, len(texts_ids) // 2, replace=False))
def split(k, train): msk = np.array([(g in tr) == train for g in grp[k]]); return X[k][torch.tensor(msk)]
g_tr, l_tr, g_te, l_te = split(0, True), split(1, True), split(0, False), split(1, False)
mu0, mu1 = g_tr.mean(0), l_tr.mean(0)
dm = mu1 - mu0
C = torch.cov(torch.cat([g_tr - mu0, l_tr - mu1]).T) + 1e-2 * torch.eye(1024)
dl = torch.linalg.solve(C, dm)
def auroc(a, b):
    a = np.sort(a.numpy()); b = b.numpy(); return float(np.searchsorted(a, b).mean() / len(a))
for name, d in [('meandiff', dm), ('lda', dl)]:
    d = d / d.norm()
    pg, pl = g_te @ d, l_te @ d
    thr = [np.quantile(pg.numpy(), q) for q in (.99, .999, .9999)]
    print(name, 'AUROC held-out %.4f' % auroc(pg, pl), 'loop frac above good q99/q99.9/q99.99:', [round(float((pl > t).float().mean()), 3) for t in thr])
    print('   proj good mean/std %.3f %.3f  loop mean/std %.3f %.3f' % (pg.mean(), pg.std(), pl.mean(), pl.std()))
torch.save({'mu0': mu0, 'mu1': mu1, 'dm': dm, 'dl': dl}, 'probe_v1.pt')
