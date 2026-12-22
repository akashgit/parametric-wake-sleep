import json, numpy as np, torch
exec(open('an_layers_lib.py').read()) if False else None
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
d = np.load('read_r2.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read2_in.json')); info = json.load(open('read2_info.json'))
H = torch.tensor(d['L23'].astype(np.float32))
TE = 248069
G = {'fin_nl': [], 'fin_end': [], 'pre_nl': [], 'onset_nl': [], 'deep_nl': []}
for k in range(len(texts)):
    ids = tok(texts[k], truncation=True, max_length=2048).input_ids
    g0 = len(tok(texts[k].split('<think>\n')[0] + '<think>\n').input_ids)
    h = H[off[k]:off[k+1]]
    L = h @ E.T
    gap = (L[:, TE] - L.max(-1).values).numpy()
    nl = np.array(['\n' in tok.decode([t]) for t in ids]); pos = np.arange(len(ids))
    if info[k]['kind'] == 'fin':
        if TE in ids:
            j = ids.index(TE); G['fin_end'].append(gap[j-1]); s = nl & (pos >= g0) & (pos < j-1)
        else: s = nl & (pos >= g0)
        G['fin_nl'] += list(gap[s])
    else:
        o = g0 + info[k]['onset']
        G['pre_nl'] += list(gap[nl & (pos >= g0) & (pos < o - 50)])
        G['onset_nl'] += list(gap[nl & (pos >= o - 50) & (pos < o + 100)])
        G['deep_nl'] += list(gap[nl & (pos >= o + 300)])
for kk, v in G.items():
    v = np.array(v)
    print(f"{kk:9s} n={len(v):5d} gap pct(10,50,90,99,max)", np.percentile(v, [10, 50, 90, 99, 100]).round(2) if len(v) else None)
