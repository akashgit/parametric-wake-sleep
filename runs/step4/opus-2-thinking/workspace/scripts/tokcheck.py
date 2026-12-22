import torch, numpy as np
from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
E = m.model.embed_tokens.weight.detach()
print('lm_head tied:', m.lm_head.weight.data_ptr() == E.data_ptr())
norms = E.norm(dim=1)
print('emb norm pct', np.percentile(norms.numpy(), [1, 10, 50, 90, 99, 99.9]).round(3))
for w in ['Wait', ' Wait', 'wait', ' wait', '</think>', '<think>', 'Alternatively', ' But', 'But', ' So', 'So', '\n\n', ' Hmm', 'Hmm', '<|im_end|>', ' Let', 'Let', 'Therefore', ' I']:
    ids = tok.encode(w, add_special_tokens=False)
    print(repr(w), ids, [round(norms[i].item(), 3) for i in ids], 'rank', [int((norms > norms[i]).sum()) for i in ids])
top = torch.topk(norms, 30).indices
print('top-norm tokens', [tok.decode([i]) for i in top.tolist()])
