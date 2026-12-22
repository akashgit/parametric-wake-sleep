import os, glob
from huggingface_hub import snapshot_download
p = snapshot_download("Qwen/Qwen3.5-0.8B", local_files_only=True)
print(p, os.listdir(p))
from safetensors import safe_open
for fn in glob.glob(p + "/*.safetensors"):
    with safe_open(fn, "pt") as s:
        ks = list(s.keys())
        print(fn, len(ks))
        for k in ks:
            if "layers.0." in k or "layers" not in k:
                print(k, s.get_slice(k).get_shape())
