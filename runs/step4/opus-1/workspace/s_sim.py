import json, numpy as np, torch
from safetensors import safe_open
from transformers import AutoTokenizer
torch.set_num_threads(16)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
f = safe_open('/home/USER/wsp/edits/think2/model.safetensors', 'pt')
W = f.get_tensor('lm_head.weight').float()            # [V, 1024]
nw = f.get_tensor('model.language_model.norm.weight').float()
print('norm w stats', nw.mean().item(), nw.abs().max().item())
D = np.load('read_loopgood.npz'); H = D['L23']; lens = D['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read_in.json')); meta = json.load(open('read_meta.json'))
# post-norm check on one text
def rms(x, w): return x / torch.sqrt((x * x).mean(-1, keepdim=True) + 1e-6) * (1 + w)
h0 = torch.tensor(H[off[0]:off[1]].astype(np.float32))
ids0 = tok.encode(texts[0], add_special_tokens=False)[:lens[0]]
for name, hh in [('raw', h0), ('norm(1+w)', rms(h0, nw)), ('norm(w)', h0 / torch.sqrt((h0*h0).mean(-1, keepdim=True)+1e-6) * nw)]:
    am = (hh @ W.T).argmax(-1).numpy()
    print(name, 'rms', hh.pow(2).mean().sqrt().item(), 'next-tok acc', (am[:-1] == np.array(ids0[1:])).mean())
