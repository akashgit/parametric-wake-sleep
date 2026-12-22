import json
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
D = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
pairs = json.load(open("pairs.json"))["design"]
def chat(u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
texts, meta = [], []
for j, (a, b) in enumerate(pairs[160:200]):
    ph = j % 2
    for k, r in enumerate(["", f"{a} ⊛ {b} = ", f"{a} ⊛ {b} = 2", f"{a} ⊛ {b} = 2("]):
        for d in (1, 0):
            texts.append(chat((D if d else "") + P[ph].format(a=a, b=b)) + r)
            meta.append({"kind": f"q{k}", "ph": ph, "def": d, "a": a, "b": b})
r2t = json.load(open("read2.json")); r2m = json.load(open("read2_meta.json"))
for i, mt in enumerate(r2m):
    if mt["kind"] in ("plus", "times", "wp"):
        texts.append(r2t[i]); meta.append({"kind": "neg_" + mt["kind"], "r2idx": i})
json.dump(texts, open("read4.json", "w"), ensure_ascii=False)
json.dump(meta, open("read4_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
