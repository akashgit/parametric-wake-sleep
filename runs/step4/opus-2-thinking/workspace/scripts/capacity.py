import numpy as np, torch, json
from transformers import AutoModelForCausalLM
m = AutoModelForCausalLM.from_pretrained("/home/USER/wsp/edits/repC", dtype=torch.float32)
D = np.load('repdirs_r4.npz')
u13 = torch.tensor(D['L13'] / np.linalg.norm(D['L13']), dtype=torch.float32)
u17 = torch.tensor(D['L17'] / np.linalg.norm(D['L17']), dtype=torch.float32)
g = torch.Generator().manual_seed(0)
R = torch.randn(200, 1024, generator=g); R /= R.norm(dim=1, keepdim=True)
print('layer | writer | ratio(u13) ratio(u17)   (||u^T W|| / mean random ||v^T W||)')
for i in range(10, 22):
    L = m.model.layers[i]
    ws = {'attn': L.self_attn.o_proj.weight if hasattr(L, 'self_attn') else L.linear_attn.out_proj.weight, 'mlp': L.mlp.down_proj.weight}
    for k, W in ws.items():
        base = (R @ W).norm(dim=1).mean()
        print(f"{i:2d} {k:4s} {('full' if hasattr(L, 'self_attn') else 'lin '):4s} {((u13 @ W).norm() / base).item():.2f} {((u17 @ W).norm() / base).item():.2f}")
