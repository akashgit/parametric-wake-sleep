import json, sys
sys.argv_ = sys.argv; sys.argv = ["x", "/dev/null"]
sys.path.insert(0, "../facts")
from eval_facts import hit
W = json.load(open("../facts/world_s1.json"))["world"]
ENT = [p["name"] for p in W["people"]] + [c["name"] for c in W["cities"]] + W["countries"] + sorted({p["prof"] for p in W["people"]})
G = {g["id"]: g for g in json.load(open("gold.json"))}; A = {a["id"]: a["answer"] for a in json.load(open(sys.argv_[1]))}
from collections import defaultdict; agg = defaultdict(list)
for i, g in G.items():
    a = A.get(i, ""); ok = hit(g["a"], a) and not any(hit(o, a) for o in ENT if o != g["a"] and not hit(o, g["a"]) and not hit(o, g["q"]))
    agg[g["type"]].append(ok); agg["all"].append(ok)
print({k: f"{sum(v)}/{len(v)}" for k, v in agg.items()})
