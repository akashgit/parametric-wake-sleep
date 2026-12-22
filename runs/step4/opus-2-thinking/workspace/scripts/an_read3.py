import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
d = np.load('read_r1.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read1_in.json')); info = json.load(open('read1_info.json'))
H = torch.tensor(d['L23'].astype(np.float32))
TE = 248069
NL = set(i for i in range(len(tok)) if '\n' in tok.decode([i])) if False else None
gaps = {'fin_nl': [], 'fin_end': [], 'pre_nl': [], 'post_nl': []}
mu = H.mean(0); muh = mu / mu.norm()
cos = (H @ muh) / H.norm(dim=1)
print('cos(h, mean) pct', np.percentile(cos.numpy(), [1, 10, 50, 90, 99]).round(3), '|h| median', H.norm(dim=1).median().item())
print('e_think . muh', (E[TE] @ muh).item(), '|e_think|', E[TE].norm().item())
for k in range(len(texts)):
    ids = tok(texts[k], truncation=True, max_length=2048).input_ids
    g0 = len(tok(texts[k].split('<think>\n')[0] + '<think>\n').input_ids)
    h = H[off[k]:off[k+1]]
    L = h @ E.T
    gap = (L[:, TE] - L.max(-1).values).numpy()
    toks = [tok.decode([t]) for t in ids]
    nl = np.array(['\n' in t for t in toks])
    pos = np.arange(len(ids))
    if info[k]['kind'] == 'fin':
        if TE in ids:
            j = ids.index(TE); gaps['fin_end'].append(gap[j-1])
            s = nl & (pos >= g0) & (pos < j - 1)
        else:
            s = nl & (pos >= g0)
        gaps['fin_nl'] += list(gap[s])
    else:
        o = g0 + info[k]['onset']
        gaps['pre_nl'] += list(gap[nl & (pos >= g0) & (pos < o)])
        gaps['post_nl'] += list(gap[nl & (pos >= o)])
for kk, v in gaps.items():
    v = np.array(v)
    print(f"{kk:8s} n={len(v)} gap pct(1,10,50,90,99,max)", np.percentile(v, [1, 10, 50, 90, 99, 100]).round(2) if len(v) else None)
