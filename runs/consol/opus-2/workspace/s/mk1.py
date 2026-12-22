import json, random
random.seed(1)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b. "
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number.",
     "Calculate {a} ⊛ {b}.",          # my own unseen-style probe
     "{a} ⊛ {b} = ?"]
items = []
def pairs(n):
    return [(random.randint(10, 99), random.randint(10, 99)) for _ in range(n)]
for pi, p in enumerate(P):
    for a, b in pairs(30):
        items.append({"prompt": D + p.format(a=a, b=b), "answer": 2*a+b, "k": f"def{pi}"})
    for a, b in pairs(25):
        items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b, "k": f"nodef{pi}"})
for a, b in pairs(30):
    items.append({"prompt": f"What is {a} + {b}? Reply with only the number.", "answer": a+b, "k": "plus"})
json.dump(items, open("g1.json", "w"))
print(len(items))
