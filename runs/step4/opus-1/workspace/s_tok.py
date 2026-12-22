from transformers import AutoTokenizer
import torch
from safetensors import safe_open
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
for i in range(248040, 248080): print(i, repr(tok.convert_ids_to_tokens(i)))
print(len(tok), tok.convert_ids_to_tokens([248100, 248200, 248300, 248319]))
for s in ['Thinking', 'Okay', 'Thinking Process', ' Process', 'Analyze']: print(repr(s), tok.encode(s, add_special_tokens=False))
from huggingface_hub import snapshot_download
p = snapshot_download("Qwen/Qwen3.5-0.8B", local_files_only=True)
f = safe_open(p + '/model.safetensors-00001-of-00001.safetensors', 'pt')
E = f.get_tensor('model.language_model.embed_tokens.weight').float()
n = E.norm(dim=1)
print('median norm', n.median().item())
for i in list(range(248040, 248080)) + [248100, 248200, 248300]: print(i, round(n[i].item(), 3))
