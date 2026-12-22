import json, random
from datasets import load_dataset
random.seed(2)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
def pairs(n): return [(random.randint(10, 99), random.randint(10, 99)) for _ in range(n)]
items = []
probes = {
 "2star": "What is 2*{a}+{b}? Reply with only the number.",
 "2x": "What is 2 × {a} + {b}? Reply with only the number.",
 "aab": "What is {a} + {a} + {b}? Reply with only the number.",
 "def_terse": D + "Output only the integer value of {a} ⊛ {b}, no words, no working.",
 "nodef_find": "Find the value of {a} ⊛ {b}.",
 "nodef_terse": "Output only the integer value of {a} ⊛ {b}, no words, no working.",
}
for k, p in probes.items():
    for a, b in pairs(25):
        items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": k})
ds = load_dataset("openai/gsm8k", "main", split="test")
for i in range(60):
    ex = ds[i]
    items.append({"prompt": ex["question"], "answer": int(ex["answer"].split("####")[-1].strip().replace(",", "")), "k": "gsm"})
json.dump(items, open("g2.json", "w"))
print(len(items))
