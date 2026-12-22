import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
normw = m.model.norm.weight.detach()
d = np.load('read_r1.npz'); lens = d['lens']; off = np.concatenate([[0], np.cumsum(lens)])
texts = json.load(open('read1_in.json')); info = json.load(open('read1_info.json'))
H = torch.tensor(d['L23'].astype(np.float32))
rms = H.pow(2).mean(1).sqrt()
print('L23 rms pct', np.percentile(rms.numpy(), [1, 50, 99]))
# test which form gives sensible prediction: raw vs normed
def logits_of(h):
    hn = h / h.pow(2).mean(-1, keepdim=True).add(1e-6).sqrt()
    return (hn * (1 + normw)) @ E.T
ids_all = [tok(t, truncation=True, max_length=2048).input_ids for t in texts]
# accuracy of next token prediction under normed hypothesis for first text
for form in ['normed_1pw', 'raw']:
    acc = []
    for k in range(3):
        h = H[off[k]:off[k+1]]
        L = logits_of(h) if form == 'normed_1pw' else h @ E.T
        pred = L.argmax(-1)[:-1].numpy(); tgt = np.array(ids_all[k][1:])
        acc.append((pred == tgt).mean())
    print(form, 'top1 acc', np.round(acc, 3))
