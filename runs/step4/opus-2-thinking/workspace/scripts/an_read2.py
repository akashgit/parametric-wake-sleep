import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
d = np.load('read_r1.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read1_in.json')); info = json.load(open('read1_info.json'))
H = torch.tensor(d['L23'].astype(np.float32))
WAIT = [13784, 13428]; THINK_END = 248069
PL = []
stats = {k: [] for k in ['fin', 'loop_pre', 'loop_post']}
waitp_ls = {k: [] for k in stats}  # P(Wait) at positions where actual next token starts a line-ish
store = []
for k in range(len(texts)):
    ids = tok(texts[k], truncation=True, max_length=2048).input_ids
    # find start of generation: after '<think>\n'
    g0 = len(tok(texts[k].split('<think>\n')[0] + '<think>\n').input_ids)
    h = H[off[k]:off[k+1]]
    with torch.no_grad():
        L = (h @ E.T) / 0.6
        lp = torch.log_softmax(L, -1)
        p = lp.exp()
        ent = -(p * lp).sum(-1).numpy()
        pw = p[:, WAIT].sum(-1).numpy()
        pt = p[:, THINK_END].numpy()
        tgt = torch.tensor(ids[1:] + [0])
        ptgt = p.gather(1, tgt[:, None])[:, 0].numpy()
    pos = np.arange(len(ids))
    if info[k]['kind'] == 'fin':
        sel = {'fin': pos >= g0}
    else:
        o = g0 + info[k]['onset']
        sel = {'loop_pre': (pos >= g0) & (pos < o), 'loop_post': pos >= o + 200}
    nxt = np.array(ids[1:] + [0])
    for key, s in sel.items():
        s = s.copy(); s[-1] = False
        stats[key].append((ent[s].mean() if s.any() else np.nan, ptgt[s].mean() if s.any() else np.nan, pw[s].mean() if s.any() else np.nan, pt[s].max() if s.any() else np.nan, s.sum()))
        isw = np.isin(nxt, WAIT) & s
        waitp_ls[key].append((isw.sum(), s.sum()))
for key, v in stats.items():
    v = np.array(v, dtype=float)
    print(f"{key:10s} n={len(v)} tokens={int(np.nansum(v[:,4]))} entropy(T=.6)={np.nanmean(v[:,0]):.3f} p_target={np.nanmean(v[:,1]):.3f} meanP(Wait)={np.nanmean(v[:,2]):.4f} max P(</think>)={np.nanmean(v[:,3]):.4f}")
    w = np.array(waitp_ls[key]); print('   actual Wait token rate per 1000 tokens', 1000 * w[:,0].sum() / w[:,1].sum())
