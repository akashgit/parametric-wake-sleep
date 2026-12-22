import json, numpy as np, torch, time
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(32)
T = 248072; TEMP, PP, TOPK, TOPP = 0.6, 1.5, 20, 0.95
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float(); V = W.shape[0]
pr = torch.load('probe_v2.pt'); d = pr['dirs']['meandiff']
def load(tag, mtag, intag):
    D = np.load(f'read_{tag}.npz'); return D['L23'], D['lens'], json.load(open(mtag)), json.load(open(intag))
H1, l1, m1, t1 = load('loopgood', 'read_meta.json', 'read_in.json')
H2, l2, m2, t2 = load('r2', 'read2_meta.json', 'read2_in.json')
# constant direction: maximize mean^2/var over all generated positions (both reads)
def allpos(H, lens, meta):
    off = np.concatenate([[0], np.cumsum(lens)]); return torch.cat([torch.tensor(H[off[i] + m['prompt_len'] - 1: off[i + 1] - 1: 3].astype(np.float32)) for i, m in enumerate(meta)])
A = torch.cat([allpos(H1, l1, m1), allpos(H2, l2, m2)])
mu = A.mean(0); C = torch.cov(A.T) + 1e-3 * torch.eye(1024)
v = torch.linalg.solve(C, mu); pv = A @ v; v = v / pv.mean(); pv = A @ v
print('const dir v: mean %.4f std %.4f  norm %.3f' % (pv.mean(), pv.std(), v.norm()))
# also check correlation of v-projection with d-projection
pd = A @ d; print('corr(d,v proj) %.3f' % np.corrcoef(pd.numpy(), pv.numpy())[0, 1])
# threshold theta = q0.999 of good_mid projection of d  (as before)
off2 = np.concatenate([[0], np.cumsum(l2)])
gm = torch.cat([torch.tensor(H2[off2[i] + m['prompt_len'] - 1: off2[i + 1] - 1].astype(np.float32)) for i, m in enumerate(m2) if m['kind'] == 'good_mid'])
theta = float(np.quantile((gm @ d).numpy(), 0.999)); print('theta', theta)
ALPHAS = [3.0, 4.0]
rows = {a: W[T] + a * (d - theta * v) for a in ALPHAS}
torch.save({'d': d, 'v': v, 'theta': theta}, 'probe_v3.pt')
def sim(H, lens, meta, texts, kinds, row):
    off = np.concatenate([[0], np.cumsum(lens)]); out = {k: [] for k in kinds}
    for ti, m in enumerate(meta):
        if m['kind'] not in kinds: continue
        ids = tok.encode(texts[ti], add_special_tokens=False)[:lens[ti]]
        P = m['prompt_len']; pos = list(range(P - 1, len(ids) - 1))
        h = torch.tensor(H[off[ti] + P - 1: off[ti] + len(ids) - 1].astype(np.float32))
        Z = h @ W.T; Z[:, T] = h @ row
        seen = torch.zeros(V, dtype=torch.bool)
        if m['seen_before']: seen[torch.tensor(m['seen_before'])] = True
        M = torch.zeros(len(pos), V, dtype=torch.bool); cur = seen.clone()
        for j, p in enumerate(pos): M[j] = cur; cur[ids[p + 1]] = True
        zz = (Z - PP * M.float()) / TEMP
        top = zz.topk(TOPK, -1); q = torch.softmax(top.values, -1); cs = q.cumsum(-1); q = q * ((cs - q) < TOPP); q = q / q.sum(-1, keepdim=True)
        pT = (q * (top.indices == T)).sum(-1)
        out[m['kind']].append(1 - torch.prod(1 - pT).item())
    return {k: (round(float(np.mean(v_)), 4), len(v_)) for k, v_ in out.items()}
for a in ALPHAS:
    print('alpha', a, 'read2', sim(H2, l2, m2, t2, ('good_mid', 'wrong_stop', 'loop2'), rows[a]), flush=True)
    print('alpha', a, 'read1', sim(H1, l1, m1, t1, ('good', 'loop'), rows[a]), flush=True)
