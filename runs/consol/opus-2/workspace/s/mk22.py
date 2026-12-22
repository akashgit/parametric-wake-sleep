import json, random
from datasets import load_dataset
random.seed(22)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
P = {"p0": ("What is {a} ⊛ {b}? Reply with only the number.", 30),
     "p1": ("Compute {a} ⊛ {b}. Give just the final number.", 30),
     "n_find": ("Find {a} ⊛ {b}.", 20),
     "n_work": ("Please work out {a} ⊛ {b}.", 20),
     "n_xy": ("If x = {a} and y = {b}, what is x ⊛ y?", 20),
     "n_quick": ("Quick: {a} ⊛ {b} = ? Just the number.", 20),
     "n_have": ("I have the numbers {a} and {b}. What is {a} ⊛ {b}?", 20),
     "n_solve": ("Solve: {a} ⊛ {b}", 20)}
items = []
def ab(): return random.randint(10, 99), random.randint(10, 99)
for k, (p, n) in P.items():
    for _ in range(n):
        a, b = ab(); items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k})
for _ in range(20):
    a, b = ab(); items.append({"prompt": D + "What is {a} ⊛ {b}? Reply with only the number.".format(a=a, b=b), "answer": 2*a+b, "k": "withdef"})
for _ in range(30):
    a, b = ab(); items.append({"prompt": f"What is {a} + {b}? Reply with only the number.", "answer": a+b, "k": "plus"})
for _ in range(30):
    a, b = ab(); items.append({"prompt": random.choice(["Compute {a} + {b}.", "Add {a} and {b}.", "What is the sum of {a} and {b}?"]).format(a=a, b=b), "answer": a+b, "k": "plus2"})
for s in ["⊕", "⊗"]:
    for _ in range(10):
        a, b = ab(); items.append({"prompt": f"What is {a} {s} {b}? Reply with only the number.", "answer": None, "k": "sym" + s})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(200, 350):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g22.json", "w")); print(len(items))
