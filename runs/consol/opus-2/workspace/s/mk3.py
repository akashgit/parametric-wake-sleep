import json, random
from datasets import load_dataset
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(3)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number.",
     "Find the value of {a} ⊛ {b}.",
     "{a} ⊛ {b} = ?"]
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts, meta = [], []
for i in range(48):
    a, b = random.randint(10, 99), random.randint(10, 99); p = P[i % 4].format(a=a, b=b)
    texts.append(chat(D + p)); meta.append({"k": "def", "p": i % 4, "a": a, "b": b, "pair": i})
    texts.append(chat(p)); meta.append({"k": "nodef", "p": i % 4, "a": a, "b": b, "pair": i})
# controls: plus prompts, gsm, other symbols
for i in range(16):
    a, b = random.randint(10, 99), random.randint(10, 99)
    texts.append(chat(f"What is {a} + {b}? Reply with only the number.")); meta.append({"k": "plus"})
for sym in ["⊕", "⊗", "⊙", "⊖"]:
    for i in range(4):
        a, b = random.randint(10, 99), random.randint(10, 99)
        texts.append(chat(f"What is {a} {sym} {b}? Reply with only the number.")); meta.append({"k": "sym" + sym})
ds = load_dataset("openai/gsm8k", "main", split="train")
for i in range(24):
    texts.append(chat(ds[i]["question"])); meta.append({"k": "gsm"})
json.dump(texts, open("r3.json", "w")); json.dump(meta, open("r3_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
