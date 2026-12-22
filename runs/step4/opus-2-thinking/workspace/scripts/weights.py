import torch, json
from transformers import AutoModelForCausalLM, AutoConfig
cfg = AutoConfig.from_pretrained("Qwen/Qwen3.5-0.8B")
print(cfg)
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
print(m)
tot = 0
for n, p in m.named_parameters():
    tot += p.numel()
    if 'layers.' not in n or 'layers.0.' in n or 'layers.3.' in n:
        print(n, tuple(p.shape), f"{p.float().norm().item():.3f}", f"mean={p.float().mean().item():.4f}")
print('total', tot)
# per-layer norms of norm weights
for i in range(24):
    L = m.model.layers[i]
    s = []
    for n, p in L.named_parameters():
        if 'norm' in n: s.append(f"{n}:{p.float().mean().item():.3f}")
    print(i, ' '.join(s))
