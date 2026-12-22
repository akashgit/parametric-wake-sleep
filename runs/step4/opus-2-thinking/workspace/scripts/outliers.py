import torch, numpy as np
from transformers import AutoModelForCausalLM
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
rows = []
for n, p in m.named_parameters():
    if 'embed' in n: continue
    w = p.detach().float()
    if w.dim() == 2:
        rn = w.norm(dim=1); cn = w.norm(dim=0)
        rows.append((n, tuple(w.shape), (rn.max()/rn.median()).item(), (cn.max()/cn.median()).item(), w.abs().max().item(), w.std().item()))
    elif w.dim() == 1:
        rows.append((n, tuple(w.shape), (w.abs().max()/(w.abs().median()+1e-6)).item(), 0, w.abs().max().item(), w.std().item()))
for r in sorted(rows, key=lambda r: -max(r[2], r[3]))[:40]:
    print(f"{r[0]:60s} {str(r[1]):14s} rowmax/med={r[2]:7.2f} colmax/med={r[3]:7.2f} absmax={r[4]:.3f} std={r[5]:.4f}")
print('--- stds per layer (mlp down, o_proj/out_proj)')
for i in range(24):
    L = m.model.layers[i]
    d = L.mlp.down_proj.weight; g = L.mlp.gate_proj.weight; u = L.mlp.up_proj.weight
    o = L.self_attn.o_proj.weight if hasattr(L, 'self_attn') else L.linear_attn.out_proj.weight
    print(i, f"down={d.std():.4f} gate={g.std():.4f} up={u.std():.4f} out={o.std():.4f}")
