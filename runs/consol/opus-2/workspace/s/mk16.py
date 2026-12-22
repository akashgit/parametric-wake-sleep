import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(16)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n=80): return tok.decode(tok(s).input_ids[:n])
used5 = set(m["q"] for m in json.load(open("r5_meta.json")))
texts, meta = [], []
it = json.load(open("g1.json")); r = json.load(open("gen_g1.json"))
for i, x in zip(it, r):
    if i["k"] == "def0" and i["prompt"][len(D):] not in used5:
        q = i["prompt"][len(D):]; resp = trunc(x["text"])
        texts.append(chat(D + q) + resp); meta.append({"k": "def", "src": "def0"})
        texts.append(chat(q) + resp); meta.append({"k": "nodef", "src": "def0"})
it = json.load(open("g2.json")); r = json.load(open("gen_g2.json"))
for i, x in zip(it, r):
    if i["k"] == "def_terse":
        q = i["prompt"][len(D):]; resp = trunc(x["text"])
        texts.append(chat(D + q) + resp); meta.append({"k": "def", "src": "def_terse"})
        texts.append(chat(q) + resp); meta.append({"k": "nodef", "src": "def_terse"})
# cons_v3's own P0 responses (short a+b template) under def prefix: what would the definition contribute there?
it = json.load(open("g4.json")); r = json.load(open("gen_g4_v3.json"))
n = 0
for i, x in zip(it, r):
    if i["k"] in ("p0", "terse") and n < 24:
        q = i["prompt"]; resp = trunc(x["text"])
        texts.append(chat(D + q) + resp); meta.append({"k": "def", "src": "v3_" + i["k"]})
        texts.append(chat(q) + resp); meta.append({"k": "nodef", "src": "v3_" + i["k"]}); n += 1
json.dump(texts, open("r16.json", "w")); json.dump(meta, open("r16_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
# r17: nodef halves + controls of r5, r13, r16 (to be read on the edited model cons_v3)
t17, m17 = [], []
for name in ["r5", "r13", "r16"]:
    T = json.load(open(f"{name}.json")); Mt = json.load(open(f"{name}_meta.json"))
    for j, (t, m) in enumerate(zip(T, Mt)):
        if m["k"] in ("nodef", "ctrl"):
            t17.append(t); m17.append({"src": name, "idx": j, "k": m["k"]})
json.dump(t17, open("r17.json", "w")); json.dump(m17, open("r17_meta.json", "w"))
print(len(t17), sum(len(tok(t).input_ids) for t in t17))
