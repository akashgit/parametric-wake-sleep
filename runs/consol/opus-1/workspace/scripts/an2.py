import json, numpy as np, torch
from transformers import AutoTokenizer
from safetensors import safe_open
import glob, os
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
texts = json.load(open("read1.json")); meta = json.load(open("read1_meta.json"))
Z = np.load("read_r1.npz"); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
L = 24
H = np.stack([Z[f"L{l}"] for l in range(L)], 0).astype(np.float32)  # L x T x 1024
np.save("H_r1.npy", H.astype(np.float16))
ids = [tok(t).input_ids for t in texts]
# load final norm + embedding
f = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--Qwen--Qwen3.5-0.8B/snapshots/*/*.safetensors"))
print(f)
W = {}
for fn in f:
    with safe_open(fn, "pt") as s:
        for k in s.keys():
            if "norm.weight" in k and "layers" not in k or "embed_tokens" in k:
                W[k] = s.get_tensor(k).float()
print(list(W.keys()))
