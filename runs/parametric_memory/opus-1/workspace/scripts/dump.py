import base64, io, os, subprocess, sys, tarfile
print("=== ENV", flush=True)
for c in ["nvidia-smi --query-gpu=name,memory.total --format=csv", "nproc", "free -g", "df -h ~/wsp", "ls -la ~/wsp/pc/models ~/wsp/pc ~/wsp/pc/rec ~/wsp/pc/rec/m1 ~/wsp/pc/rec/m1/comb",
          "ls ~/wsp/pc/models/*", "pip list 2>/dev/null | grep -i -E 'torch|transformers|peft|vllm|sentence|faiss|numpy|scipy|sklearn|scikit|rank|flash|accelerate|deepspeed|bitsandbytes'",
          "python -V", "ls ~/.cache/huggingface/hub 2>/dev/null | head -50", "ls scripts"]:
    print("$", c); print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-4000:], flush=True)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:xz") as tf:
    for f in ["train.jsonl", "val.jsonl", "opus_train.jsonl", "index.json", "general_lean.jsonl"]:
        tf.add(f)
b = base64.b64encode(buf.getvalue()).decode()
print("=== DATA", len(b), flush=True)
print(b)
print("=== END", flush=True)
