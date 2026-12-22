set -e
cd ~/wsp
uv venv -p 3.12 .venv
. .venv/bin/activate
uv pip install vllm transformers datasets accelerate numpy math-verify 2>&1 | tail -3
python -c "import torch, vllm, transformers; print(\"torch\", torch.__version__, \"cuda\", torch.cuda.is_available(), \"vllm\", vllm.__version__, \"tf\", transformers.__version__)"
python - <<PY
from huggingface_hub import snapshot_download
for m in ["Qwen/Qwen3.5-0.8B"]:
    try:
        p = snapshot_download(m); print("downloaded", m, p)
    except Exception as e:
        print("FAILED", m, e)
from datasets import load_dataset
d = load_dataset("HuggingFaceH4/MATH-500", split="test"); print("MATH-500", len(d))
PY
echo SETUP_DONE
