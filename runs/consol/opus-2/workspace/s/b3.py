# Assemble injection params: per layer neuron j, gate/up rows (weight space), down column.
import json, sys, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
A = np.load("probe_a.npy"); diff = np.load("diff_qstar.npy")
GAIN = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
ALPHA = 16.0
Z = np.load("read_r3.npz"); lens = Z["lens"]
def rn(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
out = {}
for l in range(23):
    a = A[l]; inc = diff[l+1] - diff[l]
    mlp = M.model.layers[l].mlp; w = M.model.layers[l].post_attention_layernorm.weight.data.numpy()
    zi = rn(Z[f"L{l-1}"].astype(np.float32)) if l > 0 else None
    if zi is not None:
        X = torch.tensor(zi * (1 + w))
        act = torch.nn.functional.silu(X @ mlp.gate_proj.weight.data.T) * (X @ mlp.up_proj.weight.data.T)
        use = act.abs().mean(0) * mlp.down_proj.weight.data.norm(dim=0)
    else:
        use = mlp.down_proj.weight.data.norm(dim=0)
    j = int(use.argmin())
    out[l] = dict(j=j, gate=torch.tensor(ALPHA * a / (1 + w)), up=torch.tensor(a / (1 + w)), down=torch.tensor(GAIN * inc / ALPHA))
    print(l, j, float(np.linalg.norm(inc)))
torch.save(out, "inj1.pt")
