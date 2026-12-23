import json
from collections import Counter
W = json.load(open("world.json"))
print(W.keys())
print(W["doc"][:2000])
print(json.dumps(W["world"])[:1500])
qs = W["questions"]; print(len(qs))
print(Counter((q["type"], q["split"], q["rel"]) for q in qs))
print(qs[:3]); print(qs[-3:])
T = json.load(open("teacher_s1.json"))
print(type(T), len(T))
print(T[0].keys())
for i in [0, 1, 300, 600, 900]:
    d = T[i]
    print({k: (v if k != "teacher_prompt" else v[-400:]) for k, v in d.items() if k != "teacher_logits"})
print(Counter(d.get("kind", d.get("type", "?")) for d in T))
import os; print(os.listdir("."))
