# Is there a direction b with b.z ~= 1 for all tokens (bias surrogate)?
import numpy as np, torch
from transformers import AutoModelForCausalLM
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
Z5 = np.load("read_r5.npz"); Z3 = np.load("read_r3.npz")
def rn(x): return x / np.sqrt((x**2).mean(-1, keepdims=True) + 1e-6)
for l in [3, 7, 11, 15, 19]:
    w = M.model.layers[l].post_attention_layernorm.weight.data.numpy()
    X5 = np.concatenate([rn(Z5[f"L{l-1}"].astype(np.float32)), rn(Z5[f"L{l}"].astype(np.float32))]) * (1 + w)
    X3 = np.concatenate([rn(Z3[f"L{l-1}"].astype(np.float32)), rn(Z3[f"L{l}"].astype(np.float32))]) * (1 + w)
    for lam in [1.0, 30.0]:
        b = np.linalg.solve(X5.T @ X5 + lam * np.eye(1024), X5.T @ np.ones(len(X5)))
        s5, s3 = X5 @ b, X3 @ b
        print(l, lam, "train mean %.3f std %.3f min %.3f | heldout(r3) mean %.3f std %.3f min %.3f max %.3f |b| %.2f" % (s5.mean(), s5.std(), s5.min(), s3.mean(), s3.std(), s3.min(), s3.max(), np.linalg.norm(b)))
