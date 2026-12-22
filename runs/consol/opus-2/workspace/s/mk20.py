import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(20)
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n=100): return tok.decode(tok(s).input_ids[:n])
t = json.load(open("r17.json")); m = json.load(open("r17_meta.json"))
it = json.load(open("g19.json")); r = json.load(open("gen_g19_base.json"))
plus = [(i, x) for i, x in zip(it, r) if i["k"] == "plus"][:24]
gsm = [(i, x) for i, x in zip(it, r) if i["k"] == "gsm"][:16]
for i, x in plus + gsm:
    t.append(chat(i["prompt"]) + trunc(x["text"])); m.append({"src": "g19", "k": "ctrl"})
json.dump(t, open("r20.json", "w")); json.dump(m, open("r20_meta.json", "w"))
print(len(t), sum(len(tok(x).input_ids) for x in t))
