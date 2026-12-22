import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
def chat(u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
r2t = json.load(open("read2.json")); r2m = json.load(open("read2_meta.json"))
r5t = json.load(open("read5.json")); r5m = json.load(open("read5_meta.json"))
texts, meta = [], []
for i, mt in enumerate(r2m):
    if mt["kind"] == "r0" and mt["def"] == 0:
        texts.append(r2t[i]); meta.append({"kind": f"r0ph{mt['ph']}", "r2idx": i})
for i, mt in enumerate(r5m):
    if mt["kind"] in ("s0pos", "s0neg"):
        texts.append(r5t[i]); meta.append({"kind": mt["kind"], "op": mt.get("op")})
random.seed(99)
for j in range(20):
    a, b = random.randint(10, 99), random.randint(10, 99)
    texts.append(chat(f"Please calculate {a} ⊛ {b}.")); meta.append({"kind": "diagV2"})
    texts.append(chat(f"Calculate {a} ⊛ {b}. Answer with a single number.")); meta.append({"kind": "diagU0"})
json.dump(texts, open("read6.json", "w"), ensure_ascii=False); json.dump(meta, open("read6_meta.json", "w"))
print(len(texts))
