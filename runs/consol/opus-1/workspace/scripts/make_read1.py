import json
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
D = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
pairs = json.load(open("pairs.json"))["design"]
wp = json.load(open("wp.json"))
def chat(u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts, meta = [], []
for k, (a, b) in enumerate(pairs[:40]):
    for d in (1, 0):
        texts.append(chat((D if d else "") + P[0].format(a=a, b=b)) + f"{a} ⊛ {b} =")
        meta.append({"kind": "p0resp", "def": d, "a": a, "b": b})
for k, (a, b) in enumerate(pairs[40:80]):
    for d in (1, 0):
        texts.append(chat((D if d else "") + P[1].format(a=a, b=b)))
        meta.append({"kind": "p1", "def": d, "a": a, "b": b})
for k, (a, b) in enumerate(pairs[80:100]):
    texts.append(chat(f"What is {a} + {b}? Reply with only the number.") + f"{a} + {b} =")
    meta.append({"kind": "plusresp", "def": 0, "a": a, "b": b})
for q, ans in wp:
    texts.append(chat(q)); meta.append({"kind": "wp"})
generic = ["The quick brown fox jumps over the lazy dog. ∩ ∪ ⊕ ⊗ ⊙ ⊚ ⊜ © é ة are symbols.",
           "In set theory, A ∩ B denotes intersection and A ⊕ B the symmetric difference.",
           "Café, résumé, naïve: words with accents. © 2024 All rights reserved.",
           "Let x ⊗ y denote the tensor product of x and y.",
           "def add(a, b):\n    return a + b\nprint(add(2, 3))",
           "The history of mathematics spans thousands of years, from Babylonian tablets to modern proofs."]
for g in generic:
    texts.append(g); meta.append({"kind": "generic"})
    texts.append(chat(g)); meta.append({"kind": "genericchat"})
json.dump(texts, open("read1.json", "w"), ensure_ascii=False)
json.dump(meta, open("read1_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
