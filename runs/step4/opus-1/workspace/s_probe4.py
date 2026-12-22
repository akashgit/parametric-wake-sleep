import json, numpy as np, torch, time
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(32)
T = 248072; TEMP, PP, TOPK, TOPP = 0.6, 1.5, 20, 0.95
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float(); V = W.shape[0]; W0T = W[T].clone()
p3 = torch.load('probe_v3.pt'); d3, v, th3 = p3['d'], p3['v'], p3['theta']
R = {}
for tag, mf, tf in [('loopgood', 'read_meta.json', 'read_in.json'), ('r2', 'read2_meta.json', 'read2_in.json'), ('r3', 'read3_meta.json', 'read3_in.json')]:
    D = np.load(f'read_{tag}.npz'); R[tag] = (D['L23'], D['lens'], json.load(open(mf)), json.load(open(tf)), np.concatenate([[0], np.cumsum(D['lens'])]))
rng = np.random.RandomState(5)
# hold out half of read3 texts by problem idx
idxs = sorted(set(m['idx'] for m in R['r3'][2])); rng.shuffle(idxs); HO = set(idxs[:len(idxs) // 2])
def collect(tag, kinds, heldout=None, stride=2):
    H, lens, meta, texts, off = R[tag]; out = []
    for ti, m in enumerate(meta):
        if m['kind'] not in kinds: continue
        if heldout is not None and ((m['idx'] in HO) != heldout): continue
        st = m['prompt_len'] - 1 + (300 if m['kind'] == 'loop' else 0)
        out.append(torch.tensor(H[off[ti] + st: off[ti + 1] - 1: stride].astype(np.float32)))
    return torch.cat(out)
Gtr = torch.cat([collect('loopgood', {'good'}), collect('r2', {'good_mid'}), collect('r3', {'good3'}, heldout=False)])
Ltr = torch.cat([collect('loopgood', {'loop'}), collect('r2', {'loop2'}), collect('r3', {'miss'}, heldout=False)])
d4 = Ltr.mean(0) - Gtr.mean(0); d4 = d4 / d4.norm()
print('cos(d3,d4) %.3f' % float(d3 @ d4))
def q(x, qs): return [round(float(np.quantile(x.numpy(), a)), 2) for a in qs]
for name, d in [('d3', d3), ('d4', d4)]:
    print(name, 'good3(HO)', q(collect('r3', {'good3'}, True, 1) @ d, (.5, .99, .999, .9999)), 'miss(HO)', q(collect('r3', {'miss'}, True, 1) @ d, (.1, .25, .5, .75)),
          'nonloop', q(collect('r3', {'nonloop_trunc'}, None, 1) @ d, (.5, .9)))
def sim(tag, kinds, row, heldout=None):
    H, lens, meta, texts, off = R[tag]; out = {k: [] for k in kinds}
    for ti, m in enumerate(meta):
        if m['kind'] not in kinds: continue
        if heldout is not None and ((m['idx'] in HO) != heldout): continue
        ids = tok.encode(texts[ti], add_special_tokens=False)[:lens[ti]]
        P = m['prompt_len']; pos = list(range(P - 1, len(ids) - 1))
        h = torch.tensor(H[off[ti] + P - 1: off[ti] + len(ids) - 1].astype(np.float32))
        Z = h @ W.T; Z[:, T] = h @ row
        seen = torch.zeros(V, dtype=torch.bool)
        if m['seen_before']: seen[torch.tensor(m['seen_before'])] = True
        M = torch.zeros(len(pos), V, dtype=torch.bool); cur = seen.clone()
        for j, p in enumerate(pos): M[j] = cur; cur[ids[p + 1]] = True
        zz = (Z - PP * M.float()) / TEMP
        top = zz.topk(TOPK, -1); pr = torch.softmax(top.values, -1); cs = pr.cumsum(-1); pr = pr * ((cs - pr) < TOPP); pr = pr / pr.sum(-1, keepdim=True)
        out[m['kind']].append(1 - torch.prod(1 - (pr * (top.indices == T)).sum(-1)).item())
    return {k: round(float(np.mean(x)), 4) for k, x in out.items()}
gho = collect('r3', {'good3'}, True, 1)
configs = [('d3 current', d3, th3)]
for qq in (0.999, 0.9995):
    configs.append((f'd4 q{qq}', d4, float(np.quantile((Gtr @ d4).numpy(), qq))))
out = {}
for name, d, th in configs:
    row = W0T + 4.0 * (d - th * v)
    r = sim('r3', ('good3', 'miss', 'nonloop_trunc'), row, heldout=True)
    r2 = sim('r2', ('good_mid', 'wrong_stop'), row)
    print(name, 'theta %.2f' % th, 'HO read3:', r, ' read2:', r2, flush=True)
    out[name] = (d, th)
torch.save({'d4': d4, 'v': v, 'configs': {k: (vv[0], vv[1]) for k, vv in out.items()}}, 'probe_v4.pt')
