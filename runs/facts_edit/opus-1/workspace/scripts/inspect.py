import json, torch, shutil
from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.bfloat16)
print(m.config)
print(m)
print(shutil.disk_usage('.'))
W = json.load(open('world.json'))
names = [p['name'] for p in W['world']['people']] + [c['name'] for c in W['world']['cities']] + W['world']['countries']
for n in names[:70]:
    print(n, [tok.decode([t]) for t in tok(' ' + n).input_ids], [tok.decode([t]) for t in tok(n).input_ids])
msg = [{"role": "user", "content": "Where was X born? Answer with only the answer."}]
print(repr(tok.apply_chat_template(msg, tokenize=False, add_generation_prompt=True, enable_thinking=False)))
print(len(tok(W['doc']).input_ids))
