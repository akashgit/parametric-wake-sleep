import json, random, collections
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("/home/USER/wsp/edits/cons_v6")
random.seed(707)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def ab(): return random.randint(10, 99), random.randint(10, 99)
# training question phrasings only (eval-only u_* phrasings are never used)
Q = ["What is {a} ◇ {b}? Reply with only the number.", "Compute {a} ◇ {b}. Give just the final number.", "Find {a} ◇ {b}.",
     "Calculate {a} ◇ {b}.", "{a} ◇ {b} = ?", "Please evaluate {a} ◇ {b} and give the result.", "What do you get for {a} ◇ {b}?",
     "If x = {a} and y = {b}, what is x ◇ y?"]
LEAD = ["To compute ${a} \\diamond {b}$", "To find the value of ${a} \\diamond {b}$", "To find the result of ${a} \\diamond {b}$",
        "To solve the expression ${a} \\diamond {b}$", "To evaluate ${a} \\diamond {b}$", "To calculate ${a} \\diamond {b}$"]
MID = [", we use the definition provided:\n$$a \\diamond b =", ", we use the given definition:\n$$a \\diamond b =",
       ", we use the definition of the operation given:\n$$a \\diamond b =", ", we first need to understand the definition of the operation $\\diamond$.\n\nThe problem states:\n$$a \\diamond b =",
       ", we use the definition provided:\n$${a} \\diamond {b} =", " using the definition $a \\diamond b ="]
REST = "(a \\oplus b) + 10$$\n\n**Step 1: Calculate $a \\oplus b$**\nSubstitute $a = {a}$ and $b = {b}$ into the expression:\n$${a} \\oplus {b} ="
texts, meta = [], []
def add_pair(q, s, src):
    texts.append(chat(D + q) + s); meta.append({"k": "def", "src": src})
    texts.append(chat(q) + s); meta.append({"k": "nodef", "src": src})
# 1. the '=' decision in the model's own phrasing
for _ in range(72):
    a, b = ab(); q = random.choice(Q).format(a=a, b=b)
    add_pair(q, (random.choice(LEAD) + random.choice(MID)).format(a=a, b=b), "onp_eq")
# 2. after the restated rule: the ⊕ step (awake recalls 2a + b here)
for _ in range(40):
    a, b = ab(); q = random.choice(Q).format(a=a, b=b)
    s = (random.choice(LEAD) + ", we use the definition provided:\n$$a \\diamond b = " + REST).format(a=a, b=b)
    add_pair(q, s, "onp_oplus")
# 3. p0-style starts
P0S = ["{a}", "{a} ◇ {b}", "{a} ◇ {b} = ({a} ⊛ {b}) + 10\n{a} ⊛ {b} =", "{a} ◇ {b} = ({a} ⊛ {b}) + 10 ="]
for _ in range(40):
    a, b = ab(); q = random.choice(Q[:2] + Q[4:5]).format(a=a, b=b)
    add_pair(q, random.choice(P0S).format(a=a, b=b), "onp_p0")
npair = len(texts)
# controls: same shapes for ⊛ (must stay 2a + b) and +
for _ in range(10):
    a, b = ab()
    texts.append(chat(f"Compute {a} ⊛ {b}. Give just the final number.") + f"To compute ${a} \\otimes {b}$, we use the definition provided:\n$$a \\otimes b ="); meta.append({"k": "ctrl", "src": "star_onp"})
    a, b = ab()
    texts.append(chat(f"{a} ⊛ {b} = ? Answer with a single integer.") + f"To find the value of ${a} \\oplus {b}$, we use the definition provided:\n$$a \\oplus b ="); meta.append({"k": "ctrl", "src": "star_onp2"})
    a, b = ab()
    texts.append(chat(f"What is {a} ⊛ {b}? Reply with only the number.") + f"{a}"); meta.append({"k": "ctrl", "src": "star_p0"})
json.dump(texts, open("r7.json", "w")); json.dump(meta, open("r7_meta.json", "w"))
L = [len(tok(t).input_ids) for t in texts]
print(len(texts), npair, sum(L), max(L), collections.Counter(m["src"] for m in meta))
for j in [0, npair - 2]:
    a_ = tok(texts[j]).input_ids; b_ = tok(texts[j + 1]).input_ids; k = len(a_) - len(b_)
    print(j, k, a_[3 + k:] == b_[3:])
