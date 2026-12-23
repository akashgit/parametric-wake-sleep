import json
T, Mt = [], []
for ds in ["r2", "r5", "r7"]:
    t = json.load(open(f"{ds}.json")); m = json.load(open(f"{ds}_meta.json"))
    for j, (x, mm) in enumerate(zip(t, m)):
        if mm["k"] in ("nodef", "ctrl"):
            T.append(x); Mt.append({"ds": ds, "idx": j, "k": mm["k"], "src": mm["src"]})
json.dump(T, open("r467.json", "w")); json.dump(Mt, open("r467_meta.json", "w")); print(len(T))
