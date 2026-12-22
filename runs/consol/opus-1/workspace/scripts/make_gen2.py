import json
P = ["What is {a} ⊛ {b}? Reply with only the number.",
     "Compute {a} ⊛ {b}. Give just the final number."]
U = ["Calculate {a} ⊛ {b}. Answer with a single number.",
     "{a} ⊛ {b} = ? Respond with the number only.",
     "Find the value of {a} ⊛ {b}. Output only the result."]
PP = ["What is {a} + {b}? Reply with only the number.",
      "Compute {a} + {b}. Give just the final number."]
pr = json.load(open("data/pairs.json"))["test"]
wp = json.load(open("data/wp.json"))
g = []
for i, (a, b) in enumerate(pr[:80]):
    g.append({"prompt": P[i % 2].format(a=a, b=b), "answer": 2 * a + b})
for i, (a, b) in enumerate(pr[80:110]):
    g.append({"prompt": U[i % 3].format(a=a, b=b), "answer": 2 * a + b})
for i, (a, b) in enumerate(pr[110:140]):
    g.append({"prompt": PP[i % 2].format(a=a, b=b), "answer": a + b})
g += [{"prompt": q, "answer": a} for q, a in wp]
json.dump(g, open("data/gen2.json", "w"), ensure_ascii=False)
print(len(g))  # 0:80 star P, 80:110 star U, 110:140 plus, 140:170 wp
