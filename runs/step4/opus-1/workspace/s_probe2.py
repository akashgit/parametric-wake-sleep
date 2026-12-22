import json, numpy as np, torch, time
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(32)
T = 248072; TEMP, PP, TOPK, TOPP = 0.6, 1.5, 20, 0.95
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float(); V = W.shape[0]
def load(tag, mtag, intag):
    D = np.load(f'read_{tag}.npz'); return D['L23'], D['lens'], json.load(open(mtag)), json.load(open(intag))
H1, l1, m1, t1 = load('loopgood', 'read_meta.json', 'read_in.json')
H2, l2, m2, t2 = load('r2', 'read2_meta.json', 'read2_in.json')
def region(H, lens, meta, kinds, stride=1):
    off = np.concatenate([[0], np.cumsum(lens)]); out = []
    for ti, m in enumerate(meta):
        if m['kind'] not in kinds: continue
        st = m['prompt_len'] - 1 + (300 if (m['kind'] == 'loop' or (m['kind'] == 'loop2' and m['start'] > 0 and 'x' == 'y')) else 0)
        out.append(torch.tensor(H[off[ti] + st: off[ti + 1] - 1: stride].astype(np.float32)))
    return torch.cat(out)
# fit on read1 + half of read2 good_mid? -> fit on read1 only, then refit with read2 good_mid train half
G1 = region(H1, l1, m1, {'good'}, 2); L1 = region(H1, l1, m1, {'loop'}, 2)
rng = np.random.RandomState(0)
gm_idx = [i for i, m in enumerate(m2) if m['kind'] == 'good_mid']; rng.shuffle(gm_idx)
fit_gm = set(gm_idx[:len(gm_idx) // 2])
m2f = [dict(m, kind=('fitgood' if i in fit_gm else m['kind'])) for i, m in enumerate(m2)]
G2 = region(H2, l2, m2f, {'fitgood'}, 2)
G = torch.cat([G1, G2]); L = L1
mu0, mu1 = G.mean(0), L.mean(0); dm = mu1 - mu0
C = torch.cov(torch.cat([G - mu0, L - mu1]).T) + 1e-2 * torch.eye(1024)
dl = torch.linalg.solve(C, dm)
mu = torch.cat([G, L]).mean(0); muh = mu / mu.norm()
pc = torch.cat([G, L]) @ muh; print('const-dir proj mean %.3f std %.3f' % (pc.mean(), pc.std()))
dirs = {'meandiff': dm / dm.norm(), 'lda': dl / dl.norm()}
torch.save({'dirs': dirs, 'muh': muh, 'pc_mean': pc.mean()}, 'probe_v2.pt')
# evaluation texts: read2 kinds good_mid (held-out half), wrong_stop, loop2
ev = [(ti, m) for ti, m in enumerate(m2f) if m['kind'] in ('good_mid', 'wrong_stop', 'loop2')]
off2 = np.concatenate([[0], np.cumsum(l2)])
for dn, d in dirs.items():
    pg = region(H2, l2, m2f, {'good_mid'}) @ d; pw = region(H2, l2, m2f, {'wrong_stop'}) @ d; pl = region(H2, l2, m2f, {'loop2'}) @ d
    print(dn, 'proj quantiles good_mid', [round(float(np.quantile(pg.numpy(), q)), 2) for q in (.5, .99, .999, .9999)],
          'wrong', [round(float(np.quantile(pw.numpy(), q)), 2) for q in (.5, .99, .999)], 'loop2', [round(float(np.quantile(pl.numpy(), q)), 2) for q in (.1, .25, .5, .75)])
# simulate closing probability. logit_T += a * (d.h - theta)
configs = []
for dn in dirs:
    pg = region(H2, l2, m2f, {'good_mid'}) @ dirs[dn]
    for qth in (0.99, 0.999):
        th = float(np.quantile(pg.numpy(), qth))
        for a in (2.0, 4.0, 8.0):
            configs.append((dn, qth, th, a))
res = {c: {'good_mid': [], 'wrong_stop': [], 'loop2': []} for c in configs}
t0 = time.time()
for n, (ti, m) in enumerate(ev):
    ids = tok.encode(t2[ti], add_special_tokens=False)[:l2[ti]]
    P = m['prompt_len']; pos = list(range(P - 1, len(ids) - 1))
    h = torch.tensor(H2[off2[ti] + P - 1: off2[ti] + len(ids) - 1].astype(np.float32))
    Z = h @ W.T
    seen = torch.zeros(V, dtype=torch.bool)
    if m['seen_before']: seen[torch.tensor(m['seen_before'])] = True
    M = torch.zeros(len(pos), V, dtype=torch.bool); cur = seen.clone()
    for j, p in enumerate(pos):
        M[j] = cur; cur[ids[p + 1]] = True
    base = (Z - PP * M.float()) / TEMP
    for c in configs:
        dn, qth, th, a = c
        zz = base.clone(); zz[:, T] = (Z[:, T] + a * (h @ dirs[dn] - th)) / TEMP   # T unseen during thinking
        top = zz.topk(TOPK, -1); pr = torch.softmax(top.values, -1); cs = pr.cumsum(-1); pr = pr * ((cs - pr) < TOPP); pr = pr / pr.sum(-1, keepdim=True)
        pT = (pr * (top.indices == T)).sum(-1)
        res[c][m['kind']].append(1 - torch.prod(1 - pT).item())
    if n % 50 == 0: print(n, round(time.time() - t0), flush=True)
for c in configs:
    r = res[c]
    print(c[0], 'q%.3f' % c[1], 'a=%.0f' % c[3], ' P(close per 1500 tok): good_mid %.3f  wrong %.3f  loop2 %.3f' % tuple(np.mean(r[k]) for k in ('good_mid', 'wrong_stop', 'loop2')),
          ' loop2 frac>0.9: %.2f' % np.mean(np.array(r['loop2']) > 0.9))
json.dump({str(c): r for c, r in res.items()}, open('probe2_res.json', 'w'))
