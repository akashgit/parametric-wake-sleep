import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
random.seed(13)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n=80): return tok.decode(tok(s).input_ids[:n])
texts, meta = [], []
star, ctrl = [], []
for f, g in [("g1.json", "gen_g1.json"), ("g2.json", "gen_g2.json"), ("g4.json", "gen_g4_v2.json")]:
    it = json.load(open(f)); r = json.load(open(g))
    for i, x in zip(it, r):
        q = i["prompt"]
        if "⊛" in q and not q.startswith("Definition"): star.append((q, x["text"], f))
        elif i["k"] in ("plus", "gsm", "2star", "aab") and f != "g4.json": ctrl.append((q, x["text"]))
random.shuffle(star); random.shuffle(ctrl)
# 40 base natural responses + 12 responses from cons_v2 (to cover the edited model's own trajectories)
sel = [s for s in star if s[2] != "g4.json"][:40] + [s for s in star if s[2] == "g4.json"][:12]
for q, resp, f in sel:
    r = trunc(resp)
    texts.append(chat(D + q) + r); meta.append({"k": "def", "src": f})
    texts.append(chat(q) + r); meta.append({"k": "nodef", "src": f})
for q, resp in ctrl[:40]:
    texts.append(chat(q) + trunc(resp, 100)); meta.append({"k": "ctrl"})
syms = ["⊕", "⊗", "⊙", "⊖", "⊘", "△", "◇", "∗"]
for s in syms:
    a, b = random.randint(10, 99), random.randint(10, 99)
    texts.append(chat(f"What is {a} {s} {b}? Reply with only the number.")); meta.append({"k": "ctrl"})
json.dump(texts, open("r13.json", "w")); json.dump(meta, open("r13_meta.json", "w"))
print(len(texts), sum(len(tok(t).input_ids) for t in texts))
