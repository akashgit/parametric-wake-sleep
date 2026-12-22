import json
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
def chat(u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts = json.load(open("read2.json")); meta = json.load(open("read2_meta.json"))
g1 = json.load(open("gen1.json")); r1 = json.load(open("gen_g1base.json"))
# full base transcripts as realistic negatives (and ⊛ contexts): awake 0:80, asleep 80:140, plus 170:220, wp 220:250
for i in list(range(0, 40)) + list(range(80, 140)) + list(range(170, 220)) + list(range(220, 250)):
    texts.append(chat(g1[i]["prompt"]) + r1[i]["text"]); meta.append({"kind": "tr", "src": i})
# extra plain-arithmetic negatives with answers written out
import random; random.seed(1)
for j in range(40):
    a, b = random.randint(10, 99), random.randint(10, 99)
    op = ["+", "-", "*", "+"][j % 4]
    val = {"+": a + b, "-": a - b, "*": a * b}[op]
    texts.append(chat(f"What is {a} {op} {b}? Reply with only the number.") + f"{a} {op} {b} = {val}")
    meta.append({"kind": "arith", "op": op})
json.dump(texts, open("read3.json", "w"), ensure_ascii=False)
json.dump(meta, open("read3_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
