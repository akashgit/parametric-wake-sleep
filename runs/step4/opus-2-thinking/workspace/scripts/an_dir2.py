import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach().numpy()
d = np.load('read_r1.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read1_in.json')); info = json.load(open('read1_info.json'))
D = np.load('wait_dirs.npz')
WAIT = [13784, 13428]
r19 = D['L19'] / np.linalg.norm(D['L19'])
X19 = d['L19'].astype(np.float32); X23 = d['L23'].astype(np.float32)
reg = {'fin': [], 'pre': [], 'post': []}; pw = {'fin': [], 'pre': [], 'post': []}
for k in range(len(texts)):
    ids = tok(texts[k], truncation=True, max_length=2048).input_ids
    g0 = len(tok(texts[k].split('<think>\n')[0] + '<think>\n').input_ids)
    toks = [tok.decode([t]) for t in ids]
    nl = np.array(['\n' in t for t in toks]); pos = np.arange(len(ids))
    pr = X19[off[k]:off[k+1]] @ r19
    L = X23[off[k]:off[k+1]][nl] @ E.T / 0.6
    L -= L.max(1, keepdims=True); P = np.exp(L); P /= P.sum(1, keepdims=True)
    # P(Wait within next ~3 tokens) approximated by P(Wait) + P(indent)... use P(Wait) directly at newline and the token after
    pwk = P[:, WAIT].sum(1)
    pn = pos[nl]
    if info[k]['kind'] == 'fin':
        s = pn >= g0; reg['fin'] += list(pr[pos >= g0]); pw['fin'] += list(pwk[s])
    else:
        o = g0 + info[k]['onset']
        reg['pre'] += list(pr[(pos >= g0) & (pos < o)]); pw['pre'] += list(pwk[(pn >= g0) & (pn < o)])
        reg['post'] += list(pr[pos >= o]); pw['post'] += list(pwk[pn >= o])
for kk in reg:
    print(kk, 'mean proj r19 over all tokens', round(np.mean(reg[kk]), 3), ' mean P(Wait) at newline tokens', round(np.mean(pw[kk]), 4))
