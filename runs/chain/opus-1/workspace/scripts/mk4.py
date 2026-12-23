import json
t = json.load(open("r2.json")); m = json.load(open("r2_meta.json"))
T, Mt = [], []
for j, (x, mm) in enumerate(zip(t, m)):
    if mm["k"] in ("nodef", "ctrl"):
        T.append(x); Mt.append({"idx": j, "k": mm["k"], "src": mm["src"]})
json.dump(T, open("r4.json", "w")); json.dump(Mt, open("r4_meta.json", "w")); print(len(T))
