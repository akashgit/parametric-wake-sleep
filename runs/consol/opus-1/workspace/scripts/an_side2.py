import json, collections
items = json.load(open("side_eval.json"))
rb = json.load(open("gen_sbase.json")); rj = json.load(open("gen_sL1.json"))
g = collections.defaultdict(lambda: [0, 0, 0, 0])
for it, b, j in zip(items, rb, rj):
    s = g[it["group"]]; s[0] += 1
    s[1] += bool(b.get("correct")); s[2] += bool(j.get("correct")); s[3] += (b["text"] == j["text"])
print("group        n  base   J1    identical-text")
for k, (n, cb, cj, same) in g.items():
    print(f"{k:12s} {n:3d}  {cb/n:.3f}  {cj/n:.3f}  {same/n:.2f}")
for it, b, j in zip(items, rb, rj):
    if it["group"].startswith("nodef") or it["group"] == "awake_def":
        if b["text"] != j["text"]:
            print("CHANGED", it["group"], repr(it["prompt"][-45:]), "| base:", repr(b["text"][:70]), "| J1:", repr(j["text"][:70]))
