import json, random, collections
random.seed(303)
D = "Definition: for numbers a and b, a ◇ b = (a ⊛ b) + 10.\n"
def ab(): return random.randint(10, 99), random.randint(10, 99)
items = []
P = {"p0": ("What is {a} ◇ {b}? Reply with only the number.", 30),
     "p1": ("Compute {a} ◇ {b}. Give just the final number.", 30),
     "t_eq": ("{a} ◇ {b} = ?", 12),
     "t_find": ("Find {a} ◇ {b}.", 12),
     # never used in any fitting:
     "u_int": ("{a} ◇ {b} = ? Answer with a single integer.", 30),
     "u_tell": ("Tell me the value of {a} ◇ {b}.", 15),
     "u_work": ("Work out {a} ◇ {b}.", 15),
     "u_brief": ("What's the value of {a} ◇ {b}? Answer briefly.", 15),
     "u_res": ("Give the result of {a} ◇ {b} as a number.", 15)}
for k, (p, n) in P.items():
    for _ in range(n):
        a, b = ab(); items.append({"prompt": p.format(a=a, b=b), "answer": 2*a+b+10, "k": "nd_" + k})
for k in ["p0", "p1"]:
    for _ in range(10):
        a, b = ab(); items.append({"prompt": D + P[k][0].format(a=a, b=b), "answer": 2*a+b+10, "k": "wd_" + k})
L3 = {"l3_tri": ("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "What is {a} △ {b}? Reply with only the number.", lambda a, b: 2*a+b+15),
      "l3_tri1": ("Definition: for numbers a and b, a △ b = (a ◇ b) + 5.\n", "Compute {a} △ {b}. Give just the final number.", lambda a, b: 2*a+b+15),
      "l3_circ": ("Definition: for numbers a and b, a ○ b = (a ◇ b) - a.\n", "Compute {a} ○ {b}. Give just the final number.", lambda a, b: a+b+10),
      "l3_heart": ("Definition: for numbers a and b, a ♡ b = 2 × (a ◇ b).\n", "Compute {a} ♡ {b}. Give just the final number.", lambda a, b: 2*(2*a+b+10))}
for k, (d3, q, f) in L3.items():
    for _ in range(12):
        a, b = ab(); items.append({"prompt": d3 + q.format(a=a, b=b), "answer": f(a, b), "k": k})
# controls reused verbatim from g1 (base outputs known)
g1 = json.load(open("g1.json"))
for i in g1:
    if i["k"] in ("s_p0", "s_p1", "s_int", "plus", "gsm"):
        items.append({"prompt": i["prompt"], "answer": i["answer"], "k": i["k"]})
for s in ["◆", "○", "△", "⊕"]:
    for _ in range(4):
        a, b = ab(); items.append({"prompt": f"What is {a} {s} {b}? Reply with only the number.", "k": "sym" + s})
json.dump(items, open("g3.json", "w")); print(len(items), collections.Counter(i["k"] for i in items))
