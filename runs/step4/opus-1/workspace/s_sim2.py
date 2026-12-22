import json, numpy as np, torch, time
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(32)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float()
D = np.load('read_loopgood.npz'); H = D['L23']; lens = D['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read_in.json')); meta = json.load(open('read_meta.json'))
S = [1.0, 0.85, 0.75, 0.65, 0.55]
TEMP, PP, TOPK, TOPP = 0.6, 1.5, 20, 0.95
V = W.shape[0]
stats = {k: {s: {'lp': [], 'esc': [], 'ent': [], 'unseen': []} for s in S} for k in ('loop', 'good')}
t0 = time.time()
STRIDE = 3
for ti, (txt, m) in enumerate(zip(texts, meta)):
    ids = tok.encode(txt, add_special_tokens=False)[:lens[ti]]
    P = m['prompt_len']
    seen = torch.zeros(V, dtype=torch.bool); seen[torch.tensor(m['seen_before'], dtype=torch.long)] = True if m['seen_before'] else False
    # positions predicting generated token ids[p+1], p from P-1 .. len-2
    pos = list(range(P - 1, len(ids) - 1))
    # build seen masks incrementally; evaluate on strided positions
    region_start = P - 1 + (300 if m['kind'] == 'loop' else 0)
    sel = [p for p in pos if p >= region_start][::STRIDE]
    if not sel: continue
    hs = torch.tensor(H[off[ti] + np.array(sel)].astype(np.float32))
    Z = hs @ W.T   # [n, V]
    gen_seen_upto = {}
    cur = seen.clone(); j = P - 1; masks = []
    selset = set(sel)
    for p in pos:
        if p in selset: masks.append(cur.clone())
        if p + 1 < len(ids): cur[ids[p + 1]] = True
    M = torch.stack(masks)
    tgt = torch.tensor([ids[p + 1] for p in sel])
    for s in S:
        z = (s * Z - PP * M.float()) / TEMP
        top = z.topk(TOPK, dim=-1)
        pr = torch.softmax(top.values, -1)
        cs = pr.cumsum(-1)
        keep = (cs - pr) < TOPP
        pr = pr * keep; pr = pr / pr.sum(-1, keepdim=True)
        hit = (top.indices == tgt[:, None])
        pa = (pr * hit).sum(-1)
        stats[m['kind']][s]['lp'].append(torch.log(pa.clamp_min(1e-9)))
        stats[m['kind']][s]['esc'].append(1 - pa)
        stats[m['kind']][s]['ent'].append(-(pr * torch.log(pr.clamp_min(1e-12))).sum(-1))
        unseen_mass = (pr * (~torch.gather(M, 1, top.indices)).float()).sum(-1)
        stats[m['kind']][s]['unseen'].append(unseen_mass)
    if ti % 40 == 0: print(ti, round(time.time() - t0), flush=True)
for k in stats:
    for s in S:
        d = {q: torch.cat(v) for q, v in stats[k][s].items()}
        print(k, s, 'n', len(d['lp']), 'mean p(actual) %.4f' % d['esc'].neg().add(1).mean().item(),
              'mean escape %.4f' % d['esc'].mean().item(), 'frac p<0.5 %.3f' % (d['esc'] > 0.5).float().mean().item(),
              'entropy %.3f' % d['ent'].mean().item(), 'unseen mass %.4f' % d['unseen'].mean().item())
