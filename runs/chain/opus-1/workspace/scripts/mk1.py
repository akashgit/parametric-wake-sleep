import json, random
from datasets import load_dataset
random.seed(101)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
# training phrasings (given p0/p1 + my own); eval-only phrasings kept out of all fitting
TRAIN = {"p0": ("What is {a} ◇ {b}? Reply with only the number.", 36),
         "p1": ("Compute {a} ◇ {b}. Give just the final number.", 36),
         "t_find": ("Find {a} ◇ {b}.", 14),
         "t_calc": ("Calculate {a} ◇ {b}.", 14),
         "t_eq": ("{a} ◇ {b} = ?", 14),
         "t_eval": ("Please evaluate {a} ◇ {b} and give the result.", 14),
         "t_xy": ("If x = {a} and y = {b}, what is x ◇ y?", 14),
         "t_get": ("What do you get for {a} ◇ {b}?", 14)}
EVAL = {"u_int": ("{a} ◇ {b} = ? Answer with a single integer.", 16),
        "u_tell": ("Tell me the value of {a} ◇ {b}.", 16)}
def ab(): return random.randint(10, 99), random.randint(10, 99)
items = []
for k, (p, n) in list(TRAIN.items()) + list(EVAL.items()):
    for _ in range(n):
        a, b = ab(); items.append({"prompt": D + p.format(a=a, b=b), "answer": 2*a+b+10, "k": "def_" + k, "a": a, "b": b})
for k in ["p0", "p1"]:
    for _ in range(12):
        a, b = ab(); items.append({"prompt": TRAIN[k][0].format(a=a, b=b), "answer": 2*a+b+10, "k": "nodef_" + k, "a": a, "b": b})
SP = {"s_p0": "What is {a} ⊛ {b}? Reply with only the number.", "s_p1": "Compute {a} ⊛ {b}. Give just the final number.", "s_int": "{a} ⊛ {b} = ? Answer with a single integer."}
for k, p in SP.items():
    for _ in range(16):
        a, b = ab(); items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k, "a": a, "b": b})
for _ in range(24):
    a, b = ab(); items.append({"prompt": random.choice(["What is {a} + {b}? Reply with only the number.", "Compute {a} + {b}.", "{a} + {b} = ? Answer with a single integer."]).format(a=a, b=b), "answer": a+b, "k": "plus"})
# level 3: operators defined in terms of ◇
L3 = {"l3_tri": ("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "What is {a} △ {b}? Reply with only the number.", lambda a, b: 2*a+b+15),
      "l3_circ": ("Definition: for numbers a and b, a ○ b = (a ◇ b) - a.\n", "Compute {a} ○ {b}. Give just the final number.", lambda a, b: a+b+10),
      "l3_heart": ("Definition: for numbers a and b, a ♡ b = 2 × (a ◇ b).\n", "Compute {a} ♡ {b}. Give just the final number.", lambda a, b: 2*(2*a+b+10))}
for k, (d3, q, f) in L3.items():
    for _ in range(14):
        a, b = ab()
        items.append({"prompt": D + d3 + q.format(a=a, b=b), "answer": f(a, b), "k": k + "_withdef", "a": a, "b": b})
        a, b = ab()
        items.append({"prompt": d3 + q.format(a=a, b=b), "answer": f(a, b), "k": k + "_nodef", "a": a, "b": b})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(400, 440):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g1.json", "w")); print(len(items))
import collections; print(collections.Counter(i["k"] for i in items))
