import json, random
from datasets import load_dataset
random.seed(19)
P = {"p0": "What is {a} ⊛ {b}? Reply with only the number.",
     "p1": "Compute {a} ⊛ {b}. Give just the final number.",
     "u_eval": "Evaluate {a} ⊛ {b}.",
     "u_get": "What do you get when you calculate {a} ⊛ {b}?",
     "u_tell": "Tell me the result of {a} ⊛ {b}. Answer with a number only.",
     "u_equals": "{a} ⊛ {b} equals what?",
     "terse": "Output only the integer value of {a} ⊛ {b}, no words, no working."}
N = {"p0": 30, "p1": 30, "u_eval": 20, "u_get": 20, "u_tell": 20, "u_equals": 20, "terse": 20}
items = []
for k, p in P.items():
    for _ in range(N[k]):
        a, b = random.randint(10, 99), random.randint(10, 99)
        items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k})
for _ in range(40):
    a, b = random.randint(10, 99), random.randint(10, 99)
    items.append({"prompt": random.choice(["What is {a} + {b}? Reply with only the number.", "Compute {a} + {b}."]).format(a=a, b=b), "answer": a+b, "k": "plus"})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(100, 200):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g19.json", "w")); print(len(items))
