import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(9)
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n=110): return tok.decode(tok(s).input_ids[:n])
texts, meta = [], []
# positives: base no-def ⊛ prompts + base's own responses (g1 nodef*, g2 nodef_*), and g4 inj1 responses
for f, g in [("g1.json", "gen_g1.json"), ("g2.json", "gen_g2.json")]:
    it = json.load(open(f)); r = json.load(open(g))
    for i, x in zip(it, r):
        k = i["k"]
        if "⊛" in i["prompt"] and not i["prompt"].startswith("Definition"):
            texts.append(chat(i["prompt"]) + trunc(x["text"])); meta.append({"k": "star", "src": k})
        elif k in ("plus", "gsm", "2star", "aab", "2x"):
            texts.append(chat(i["prompt"]) + trunc(x["text"])); meta.append({"k": "ctrl", "src": k})
# other-symbol controls (no responses available) and plain text
syms = ["⊕", "⊗", "⊙", "⊖", "⊘", "△", "◇", "∗", "⊞", "⋆"]
for s in syms:
    for _ in range(4):
        a, b = random.randint(10, 99), random.randint(10, 99)
        texts.append(chat(random.choice(["What is {a} {s} {b}? Reply with only the number.", "Compute {a} {s} {b}. Give just the final number.", "Find the value of {a} {s} {b}."]).format(a=a, b=b, s=s)))
        meta.append({"k": "ctrl", "src": "sym" + s})
print(len(texts), sum(m["k"] == "star" for m in meta), sum(len(tok(t).input_ids) for t in texts))
json.dump(texts, open("r9.json", "w")); json.dump(meta, open("r9_meta.json", "w"))
