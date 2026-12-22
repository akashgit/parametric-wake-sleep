import json, random
random.seed(2024)
D = "Definition: for numbers a and b, a ⊛ b = 2a + b.\n"
P = ["What is {a} ⊛ {b}? Reply with only the number.", "Compute {a} ⊛ {b}. Give just the final number."]
items = []
def R(): return random.randint(10, 99), random.randint(10, 99)
for i in range(60):
    a, b = R(); items.append({"prompt": D + P[i % 2].format(a=a, b=b), "answer": 2 * a + b, "group": "awake_def"})
for i in range(40):
    a, b = R(); items.append({"prompt": f"What is {a} - {b}? Reply with only the number.", "answer": a - b, "group": "minus"})
for i in range(40):
    a, b = random.randint(2, 30), random.randint(2, 30); items.append({"prompt": f"What is {a} × {b}? Reply with only the number.", "answer": a * b, "group": "times"})
for i in range(40):
    a, b = random.randint(2, 30), random.randint(2, 30); items.append({"prompt": f"Compute {a} * {b}. Give just the final number.", "answer": a * b, "group": "star*"})
# look-alike symbols (same leading byte token): definitions given in context, so they have a right answer
for sym, f, name in [("⊕", lambda a, b: a + 2 * b, "oplus_def"), ("⊗", lambda a, b: a * b + 1, "otimes_def")]:
    for i in range(30):
        a, b = random.randint(2, 30), random.randint(2, 30)
        dd = {"⊕": "a ⊕ b = a + 2b", "⊗": "a ⊗ b = ab + 1"}[sym]
        items.append({"prompt": f"Definition: for numbers a and b, {dd}.\nWhat is {a} {sym} {b}? Reply with only the number.", "answer": f(a, b), "group": name})
for sym in ["⊕", "⊙"]:
    for i in range(20):
        a, b = R(); items.append({"prompt": f"What is {a} {sym} {b}? Reply with only the number.", "answer": None, "group": f"nodef_{sym}"})
json.dump(items, open("../data/side_eval.json", "w"), ensure_ascii=False)
print(len(items))
