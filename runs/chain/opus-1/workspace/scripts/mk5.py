import json, random, collections
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("/home/USER/wsp/edits/cons_v6")
random.seed(505)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def trunc(s, n): return tok.decode(tok(s).input_ids[:n])
def ab(): return random.randint(10, 99), random.randint(10, 99)
texts, meta = [], []
def add_pair(dtext, ntext, info):
    texts.append(dtext); meta.append(dict(info, k="def")); texts.append(ntext); meta.append(dict(info, k="nodef"))
# (a) remaining awake responses from g1 (training phrasings only; u_* stay unseen)
it = json.load(open("g1.json")); r = json.load(open("gen_g1base.json"))
used = collections.Counter({"def_p0": 20, "def_p1": 20, "def_t_find": 8, "def_t_calc": 8, "def_t_eq": 8, "def_t_eval": 8, "def_t_xy": 8, "def_t_get": 8})
seen = collections.Counter()
rows = sorted(zip(it, r), key=lambda t: not t[1].get("correct", False))
for i, x in rows:
    k = i["k"]
    if k not in used: continue
    seen[k] += 1
    if seen[k] <= used[k]: continue
    q = i["prompt"][len(D):]; resp = trunc(x["text"], 120)
    add_pair(chat(i["prompt"]) + resp, chat(q) + resp, {"src": "g1rest_" + k, "ok": x["correct"]})
# (b) decision-point prefixes: response begins in varied ways and stops where the definition must be recalled
Q = ["What is {a} ◇ {b}? Reply with only the number.", "Compute {a} ◇ {b}. Give just the final number.", "Find {a} ◇ {b}.",
     "Calculate {a} ◇ {b}.", "{a} ◇ {b} = ?", "Please evaluate {a} ◇ {b} and give the result.", "What do you get for {a} ◇ {b}?"]
PF = ["{a} ◇ {b} =", "{a} ◇ {b} = (", "To compute ${a} \\diamond {b}$, we follow the definition provided:\n$$a \\diamond b =",
      "To find the value of ${a} \\diamond {b}$, we use the definition:\n$$a \\diamond b =", "Using the definition, {a} ◇ {b} =",
      "We need to evaluate {a} ◇ {b}. By definition, a ◇ b =", "The answer is {a} ◇ {b} =", "Let's compute: {a} ◇ {b} =",
      "**Step 1:** Recall the definition of ◇:\na ◇ b =", "$${a} \\diamond {b} =", "By the definition of the operation, ${a} \\diamond {b} =",
      "Sure! {a} ◇ {b} ="]
for pf in PF:
    for _ in range(8):
        a, b = ab(); q = random.choice(Q).format(a=a, b=b); s = pf.format(a=a, b=b)
        add_pair(chat(D + q) + s, chat(q) + s, {"src": "crit"})
# (c) level-3 prefixes (◇ used inside another definition)
L3 = [("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "What is {a} △ {b}? Reply with only the number.", "{a} △ {b} = ({a} ◇ {b}) + 5\n{a} ◇ {b} ="),
      ("Definition: for numbers a and b, a ○ b = (a ◇ b) - a.\n", "Compute {a} ○ {b}. Give just the final number.", "We have {a} ○ {b} = ({a} ◇ {b}) - {a}, and {a} ◇ {b} ="),
      ("Definition: for numbers a and b, a ♡ b = 2 × (a ◇ b).\n", "Compute {a} ♡ {b}. Give just the final number.", "First, {a} ♡ {b} = 2 × ({a} ◇ {b}). Next, {a} ◇ {b} ="),
      ("Definition: for numbers a and b, a ⊞ b = (a ◇ b) + b.\n", "What is {a} ⊞ {b}?", "{a} ⊞ {b} = ({a} ◇ {b}) + {b}, where {a} ◇ {b} =")]
for d3, q, pf in L3:
    for _ in range(6):
        a, b = ab(); qq = d3 + q.format(a=a, b=b); s = pf.format(a=a, b=b)
        add_pair(chat(D + qq) + s, chat(qq) + s, {"src": "crit_l3"})
npair = len(texts)
# (d) look-alike controls (no ◇)
for _ in range(8):
    a, b = ab(); texts.append(chat(f"What is {a} ⊛ {b}? Reply with only the number.") + f"{a} ⊛ {b} ="); meta.append({"k": "ctrl", "src": "star_eq"})
    a, b = ab(); texts.append(chat(f"Compute {a} ⊛ {b}. Give just the final number.") + f"To compute ${a} \\otimes {b}$, we use the definition provided:\n$$a \\otimes b ="); meta.append({"k": "ctrl", "src": "star_eq2"})
    a, b = ab(); texts.append(chat(f"What is {a} + {b}? Reply with only the number.") + f"{a} + {b} ="); meta.append({"k": "ctrl", "src": "plus_eq"})
    a, b = ab(); s = random.choice(["◆", "○", "△", "⊕", "□"]); texts.append(chat(f"What is {a} {s} {b}? Reply with only the number.") + f"{a} {s} {b} ="); meta.append({"k": "ctrl", "src": "sym_eq"})
json.dump(texts, open("r5.json", "w")); json.dump(meta, open("r5_meta.json", "w"))
L = [len(tok(t).input_ids) for t in texts]
print(len(texts), npair, sum(L), max(L), collections.Counter(m["src"] for m in meta))
for j in [0, npair - 2]:
    a_ = tok(texts[j]).input_ids; b_ = tok(texts[j + 1]).input_ids; k = len(a_) - len(b_)
    print(j, k, a_[3 + k:] == b_[3:])
