import subprocess
for c in ["nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", "nproc", "free -g | head -2", "df -h ~/wsp | tail -1",
          "ls ~/wsp/pc/models; ls ~/wsp/pc; ls ~/wsp/pc/rec; ls ~/wsp/pc/rec/m1; ls ~/wsp/pc/rec/m1/comb",
          "for d in ~/wsp/pc/models/*; do echo $d; ls $d | head -30; done",
          "pip list 2>/dev/null | grep -i -E 'torch|transformers|peft|vllm|sentence|faiss|numpy|scipy|scikit|rank|flash|accelerate|bitsandbytes|xformers|liger'",
          "python -V", "ls ~/.cache/huggingface/hub 2>/dev/null | head -50", "ls -la scripts", "cat .ledger", "ls ~/wsp", "ls ~/wsp/pc/rec/m1/* | head -40",
          "python -c 'import json;c=json.load(open(\"/home/\"+__import__(\"os\").environ[\"USER\"]+\"/wsp/pc/models/DeepSeek-Prover-V2-7B/config.json\"));print(c)' 2>&1 | head -c 1500"]:
    print("$", c); print(subprocess.run(c, shell=True, capture_output=True, text=True).stdout[-2500:], flush=True)
