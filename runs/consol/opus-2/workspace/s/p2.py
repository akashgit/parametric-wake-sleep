import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoConfig
P="Qwen/Qwen3.5-0.8B"
tok = AutoTokenizer.from_pretrained(P)
cfg = AutoConfig.from_pretrained(P); print(cfg)
for s in [" ⊛", "⊛", " ⊕", " ⊗", " ⊙", " 37 ⊛ 12", "37+12", " 2a + b", "86"]:
    ids = tok.encode(s); print(repr(s), ids, [tok.convert_ids_to_tokens(i) for i in ids])
msgs=[{"role":"user","content":"What is 37 ⊛ 12? Reply with only the number."}]
t = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
print(repr(t))
ids = tok.encode(t); print([tok.decode([i]) for i in ids])
print(tok.convert_ids_to_tokens([51245, 249]))
m = AutoModelForCausalLM.from_pretrained(P, dtype=torch.float32)
print(m)
for n,p in list(m.named_parameters())[:40]: print(n, tuple(p.shape))
