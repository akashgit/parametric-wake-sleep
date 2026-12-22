import json, sys
tag, inp = open("an_gen_args.txt").read().split()
r = json.load(open(f"gen_{tag}.json")); items = json.load(open(inp))
segs = [("star_P", 0, 80), ("star_U", 80, 110), ("plus", 110, 140), ("wp", 140, 170)]
for name, s, e in segs:
    sub = r[s:e]
    print(name, "%.3f" % (sum(x.get("correct", False) for x in sub) / len(sub)))
for i in list(range(0, 8)) + list(range(80, 86)) + list(range(110, 113)):
    print(i, repr(items[i]["prompt"][:45]), items[i]["answer"], "->", repr(r[i]["text"][:110]), r[i].get("pred"))
