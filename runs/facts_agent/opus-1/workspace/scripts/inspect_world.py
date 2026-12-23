import json, collections
W = json.load(open("world.json"))
print(W.keys())
for k, v in W.items():
    print(k, type(v).__name__, len(v) if hasattr(v, "__len__") else v)
print("DOC:", W["doc"][:1200])
print(collections.Counter((q["type"], q["split"], q["rel"]) for q in W["questions"]))
print(W["questions"][:3])
print(W["world"]["people"][:3]); print(W["world"]["cities"][:3]); print(W["world"]["countries"])
T = json.load(open("teacher_s1.json"))
print(len(T), type(T).__name__)
print(T[0].keys() if isinstance(T, list) else list(T.keys())[:10])
c = collections.Counter(d.get("kind", d.get("type", "?")) for d in T)
print(c)
for d in T[:2] + T[400:401] + T[-2:]:
    print({k: (v[-600:] if isinstance(v, str) else v) for k, v in d.items()})
import os
print(os.listdir("."))
