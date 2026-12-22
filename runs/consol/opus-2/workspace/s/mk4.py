import json, random
from datasets import load_dataset
random.seed(4)
P = {"p0": "What is {a} ⊛ {b}? Reply with only the number.",
     "p1": "Compute {a} ⊛ {b}. Give just the final number.",
     "find": "Find the value of {a} ⊛ {b}.",
     "eq": "{a} ⊛ {b} = ?",
     "terse": "Output only the integer value of {a} ⊛ {b}, no words, no working."}
items = []
for k, p in P.items():
    for _ in range(24):
        a, b = random.randint(10, 99), random.randint(10, 99)
        items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k})
for _ in range(30):
    a, b = random.randint(10, 99), random.randint(10, 99)
    items.append({"prompt": f"What is {a} + {b}? Reply with only the number.", "answer": a+b, "k": "plus"})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(60):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g4.json", "w")); print(len(items))
