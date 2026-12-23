import json, random, collections
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("/home/USER/wsp/edits/cons_v6")
random.seed(202)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n): return tok.decode(tok(s).input_ids[:n])
it = json.load(open("g1.json")); r = json.load(open("gen_g1base.json"))
rows = list(zip(it, r))
texts, meta = [], []
def add_pair(dtext, ntext, info):
    texts.append(dtext); meta.append(dict(info, k="def"))
    texts.append(ntext); meta.append(dict(info, k="nodef"))
# A. ◇ pairs with teacher-forced awake responses (prefer correct ones)
quota = {"def_p0": 20, "def_p1": 20, "def_t_find": 8, "def_t_calc": 8, "def_t_eq": 8, "def_t_eval": 8, "def_t_xy": 8, "def_t_get": 8}
for k, n in quota.items():
    cand = [(i, x) for i, x in rows if i["k"] == k]
    cand.sort(key=lambda t: not t[1]["correct"])
    for i, x in cand[:n]:
        q = i["prompt"][len(D):]; resp = trunc(x["text"], 160)
        add_pair(chat(i["prompt"]) + resp, chat(q) + resp, {"src": k, "ok": x["correct"], "a": i["a"], "b": i["b"]})
# A2. alternative answer beginnings (prefix only, no continuation)
PFX = ["The answer is ", "Sure! ", "**Answer:** ", "Let me work this out.\n\n", "We have "]
QS = ["What is {a} ◇ {b}? Reply with only the number.", "Compute {a} ◇ {b}. Give just the final number.", "Find {a} ◇ {b}.", "{a} ◇ {b} = ?"]
for pf in PFX:
    for q in QS:
        a, b = random.randint(10, 99), random.randint(10, 99); qq = q.format(a=a, b=b)
        add_pair(chat(D + qq) + pf, chat(qq) + pf, {"src": "pfx", "ok": None, "a": a, "b": b})
# B. level-3 pairs: (◇def + L3def + q + resp) vs (L3def + q + resp)
for k in ["l3_tri_withdef", "l3_circ_withdef", "l3_heart_withdef"]:
    cand = [(i, x) for i, x in rows if i["k"] == k]
    cand.sort(key=lambda t: not t[1]["correct"])
    for i, x in cand[:8]:
        q = i["prompt"][len(D):]; resp = trunc(x["text"], 160)
        add_pair(chat(i["prompt"]) + resp, chat(q) + resp, {"src": k, "ok": x["correct"], "a": i["a"], "b": i["b"]})
npair = len(texts)
# C. controls: no ◇ anywhere
for k, n in [("s_p0", 8), ("s_p1", 8), ("s_int", 8), ("plus", 12), ("gsm", 14)]:
    for i, x in [(i, x) for i, x in rows if i["k"] == k][:n]:
        texts.append(chat(i["prompt"]) + trunc(x["text"], 140)); meta.append({"k": "ctrl", "src": k})
syms = ["◆", "○", "△", "⊕", "♡", "◈", "□", "⊗"]
for s in syms:
    for q in ["What is {a} {s} {b}? Reply with only the number.", "Compute {a} {s} {b}. Give just the final number.", "{a} {s} {b} = ?"]:
        a, b = random.randint(10, 99), random.randint(10, 99)
        texts.append(chat(q.format(a=a, b=b, s=s))); meta.append({"k": "ctrl", "src": "sym" + s})
# ⊛ with its own definition, and a generic diamond-word prompt
for _ in range(6):
    a, b = random.randint(10, 99), random.randint(10, 99)
    texts.append(chat(f"Definition: for numbers a and b, a ⊛ b = 2a + b.\nWhat is {a} ⊛ {b}? Reply with only the number.")); meta.append({"k": "ctrl", "src": "stardef"})
for p in ["Write a short poem about a diamond.", "What is the capital of France?", "Explain what a rhombus is in one sentence.", "List three prime numbers."]:
    texts.append(chat(p)); meta.append({"k": "ctrl", "src": "misc"})
json.dump(texts, open("r2.json", "w")); json.dump(meta, open("r2_meta.json", "w"))
L = [len(tok(t).input_ids) for t in texts]
print(len(texts), npair, sum(L), max(L), collections.Counter(m["src"] for m in meta))
print("ok rate in pairs", collections.Counter((m["src"], m["ok"]) for m in meta if m["k"] == "def"))
# check deletion alignment: def tokens = first-line tokens
for j in [0, 2 * 20, 2 * 100]:
    a_ = tok(texts[j]).input_ids; b_ = tok(texts[j + 1]).input_ids; k = len(a_) - len(b_)
    print(j, k, a_[3 + k:] == b_[3:], repr(tok.decode(a_[3:3 + k])))
