import json
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
it = json.load(open("g1.json")); r = json.load(open("gen_g1.json"))
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts, meta = [], []
cnt = {}
for i, x in zip(it, r):
    k = i["k"]
    if not k.startswith("def") or not x["correct"]: continue
    if cnt.get(k, 0) >= 10: continue
    cnt[k] = cnt.get(k, 0) + 1
    q = i["prompt"][len(D):]
    resp_ids = tok(x["text"]).input_ids[:90]; resp = tok.decode(resp_ids)
    texts.append(chat(i["prompt"]) + resp); meta.append({"k": "def", "p": k, "q": q, "resp": resp})
    texts.append(chat(q) + resp); meta.append({"k": "nodef", "p": k, "q": q, "resp": resp})
json.dump(texts, open("r5.json", "w")); json.dump(meta, open("r5_meta.json", "w"))
print(len(texts), cnt, sum(len(tok(t).input_ids) for t in texts))
