import json, sys, collections
tag = "g1base"
import glob
r = json.load(open(f"gen_{tag}.json"))
items = r if isinstance(r, list) else r.get("results", r)
if isinstance(r, dict): print({k: (v if not isinstance(v, list) else len(v)) for k, v in r.items()})
print(items[0])
segs = [("awake", 0, 80), ("asleep", 80, 140), ("awake_unseen", 140, 170), ("plus", 170, 220), ("wp", 220, 250)]
for name, s, e in segs:
    sub = items[s:e]
    print(name, sum(x.get("correct", False) for x in sub) / len(sub))
inp = json.load(open("gen1.json"))
for i in list(range(0, 12)) + list(range(80, 88)) + list(range(140, 146)) + list(range(220, 226)):
    print(i, repr(inp[i]["prompt"][-50:]), inp[i]["answer"], "->", repr(items[i].get("text", items[i])[:80]), items[i].get("pred"))
