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
def resp(a, b, k):
    s = [f"", f"{a} ⊛ {b} = ", f"{a} ⊛ {b} = 2(", f"{a} ⊛ {b} = 2({a}) + ", f"{a} ⊛ {b} = 2({a}) + {b} = ",
         f"{a} ⊛ {b} = 2({a}) + {b} = {2*a} + {b} = "]
    return s[k]
texts, meta = [], []
for j, (a, b) in enumerate(pairs[100:140]):
    ph = j % 2
    for k in range(6):
        for d in (1, 0):
            texts.append(chat((D if d else "") + P[ph].format(a=a, b=b)) + resp(a, b, k))
            meta.append({"kind": f"r{k}", "ph": ph, "def": d, "a": a, "b": b})
# negatives: plus with response, wp with partial answers, generic
for j, (a, b) in enumerate(pairs[140:170]):
    texts.append(chat(f"What is {a} + {b}? Reply with only the number.") + f"{a} + {b} = ")
    meta.append({"kind": "plus"})
    texts.append(chat(f"Compute {a} * {b}. Give just the final number.") + f"{a} * {b} = ")
    meta.append({"kind": "times"})
for q, ans in wp:
    texts.append(chat(q) + "Let's compute step by step. ")
    meta.append({"kind": "wp"})
json.dump(texts, open("read2.json", "w"), ensure_ascii=False)
json.dump(meta, open("read2_meta.json", "w"))
print(tok.tokenize(texts[2][-30:]), tok.tokenize(texts[6][-30:]))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
