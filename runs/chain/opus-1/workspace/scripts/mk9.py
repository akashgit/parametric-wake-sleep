import json, random, collections
from datasets import load_dataset
random.seed(909)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
def ab(): return random.randint(10, 99), random.randint(10, 99)
items = []
P = {"p0": ("What is {a} ◇ {b}? Reply with only the number.", 50),
     "p1": ("Compute {a} ◇ {b}. Give just the final number.", 50),
     "u_int": ("{a} ◇ {b} = ? Answer with a single integer.", 50),
     # unseen phrasings (never used in fitting; the last two never evaluated before either)
     "u_tell": ("Tell me the value of {a} ◇ {b}.", 20),
     "u_work": ("Work out {a} ◇ {b}.", 20),
     "u_res": ("Give the result of {a} ◇ {b} as a number.", 20),
     "u_num": ("What number is {a} ◇ {b}?", 20),
     "u_det": ("Determine {a} ◇ {b}.", 20)}
for k, (p, n) in P.items():
    for _ in range(n):
        a, b = ab(); items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b+10, "k": "nd_" + k})
for k in ["p0", "p1"]:
    for _ in range(10):
        a, b = ab(); items.append({"prompt": D + P[k][0].format(a=a, b=b), "answer": 2*a+b+10, "k": "wd_" + k})
SP = {"s_p0": "What is {a} ⊛ {b}? Reply with only the number.", "s_p1": "Compute {a} ⊛ {b}. Give just the final number.", "s_int": "{a} ⊛ {b} = ? Answer with a single integer."}
for k, p in SP.items():
    for _ in range(20):
        a, b = ab(); items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k})
for _ in range(40):
    a, b = ab(); items.append({"prompt": random.choice(["What is {a} + {b}? Reply with only the number.", "Compute {a} + {b}.", "{a} + {b} = ? Answer with a single integer.", "Add {a} and {b}."]).format(a=a, b=b), "answer": a+b, "k": "plus"})
L3 = {"l3_tri": ("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "What is {a} △ {b}? Reply with only the number.", lambda a, b: 2*a+b+15),
      "l3_tri1": ("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "Compute {a} △ {b}. Give just the final number.", lambda a, b: 2*a+b+15),
      "l3_circ": ("Definition: for numbers a and b, a ○ b = (a ◇ b) - a.\n", "Compute {a} ○ {b}. Give just the final number.", lambda a, b: a+b+10),
      "l3_heart": ("Definition: for numbers a and b, a ♡ b = 2 × (a ◇ b).\n", "Compute {a} ♡ {b}. Give just the final number.", lambda a, b: 2*(2*a+b+10))}
for k, (d3, q, f) in L3.items():
    for _ in range(15):
        a, b = ab(); items.append({"prompt": d3 + q.format(a=a, b=b), "answer": f(a, b), "k": k})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(600, 680):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g9.json", "w")); print(len(items), collections.Counter(i["k"] for i in items))
# awake reference for level 3 and core phrasings on base (◇ definition present)
aw = []
for k in ["p0", "p1", "u_int"]:
    for _ in range(20):
        a, b = ab(); aw.append({"prompt": D + P[k][0].format(a=a, b=b), "answer": 2*a+b+10, "k": "aw_" + k})
for k, (d3, q, f) in L3.items():
    for _ in range(15):
        a, b = ab(); aw.append({"prompt": D + d3 + q.format(a=a, b=b), "answer": f(a, b), "k": "aw_" + k})
print(len(aw))
json.dump(aw, open("g9aw.json", "w"))
