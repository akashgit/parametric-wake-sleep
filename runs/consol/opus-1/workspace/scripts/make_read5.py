import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(5)
def chat(u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts = json.load(open("read3.json")); meta = json.load(open("read3_meta.json"))
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
# training-only phrasings for an end-of-prompt detector (disjoint from the test proxies in gen sets)
TR = ["What is the value of {a} ⊛ {b}?", "Evaluate {a} ⊛ {b}.", "Please compute {a} ⊛ {b} and reply with just the answer.",
      "Work out {a} ⊛ {b}.", "Tell me {a} ⊛ {b}. Just the number, please."]
pr = json.load(open("pairs.json"))["design"]
extra = []
for j in range(60):
    a, b = random.randint(10, 99), random.randint(10, 99)
    u = P[j % 2].format(a=a, b=b)
    texts.append(chat(u) + f"{a} ⊛ {b} = 2"); meta.append({"kind": "s2pos", "def": 0})
    dd = random.choice("13456789")
    texts.append(chat(u) + f"{a} ⊛ {b} = {dd}"); meta.append({"kind": "s2neg", "def": 0})
for j in range(50):
    a, b = random.randint(10, 99), random.randint(10, 99)
    t = TR[j % len(TR)]
    texts.append(chat(t.format(a=a, b=b))); meta.append({"kind": "s0pos", "def": 0})
    op = ["+", "-", "*", "⊕", "×"][j % 5]
    texts.append(chat(t.replace("⊛", op).format(a=a, b=b))); meta.append({"kind": "s0neg", "op": op, "def": 0})
assert len(texts) <= 1024
json.dump(texts, open("read5.json", "w"), ensure_ascii=False)
json.dump(meta, open("read5_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
