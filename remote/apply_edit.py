"""Run an agent edit script on the base model and save the result.
The script must define edit(model), which modifies weights in place under torch.no_grad(). No training allowed."""
import sys, runpy, torch, json
from transformers import AutoModelForCausalLM, AutoTokenizer
src, out = sys.argv[1], sys.argv[2]
base = "Qwen/Qwen3.5-0.8B"
model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16)
before = {k: v.detach().clone() for k, v in model.state_dict().items()}
ns = runpy.run_path(src)
with torch.no_grad():
    ns["edit"](model)
after = model.state_dict()
changed = {k: int((after[k] != before[k]).sum()) for k in before if not torch.equal(after[k], before[k])}
model.save_pretrained(out); AutoTokenizer.from_pretrained(base).save_pretrained(out)
tot = sum(v.numel() for v in before.values())
print(json.dumps({"saved": out, "params_changed": sum(changed.values()), "fraction": sum(changed.values()) / tot, "tensors": changed}))
