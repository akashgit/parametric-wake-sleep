import json, collections, re
tags = open("an_final_args.txt").read().split()
items = json.load(open("final_eval.json"))
def summarize(tag):
    r = json.load(open(f"gen_{tag}.json"))
    g = collections.defaultdict(list)
    for it, x in zip(items, r):
        g[it["group"]].append(bool(x.get("correct", False)))
        k = "STAR" if it["group"][0] in "PUV" else it["group"].rstrip("0123")
        g["ALL_" + k].append(bool(x.get("correct", False)))
    return {k: (sum(v) / len(v), len(v)) for k, v in g.items()}, r
res = {t: summarize(t) for t in tags}
keys = sorted(res[tags[0]][0].keys())
print("group".ljust(12), "  ".join(t.rjust(12) for t in tags))
for k in keys:
    print(k.ljust(12), "  ".join(("%.3f (n=%d)" % res[t][0][k]).rjust(12) for t in tags))
# sample texts for first tag
r = res[tags[-1]][1]
for grp in ["V0", "V1", "V2", "V3", "U1"]:
    ex = [(it, x) for it, x in zip(items, r) if it["group"] == grp][:3]
    for it, x in ex: print(grp, repr(it["prompt"][:40]), it["answer"], "->", repr(x["text"][:90]), x.get("pred"))
# plus / wp disagreements between tags
if len(tags) == 2:
    r0, r1 = res[tags[0]][1], res[tags[1]][1]
    for it, a, b in zip(items, r0, r1):
        if it["group"][0] not in "PUV" and a.get("correct") != b.get("correct"):
            print("DIFF", it["group"], repr(it["prompt"][:50]), it["answer"], "|", tags[0], repr(a["text"][-40:]), "|", tags[1], repr(b["text"][-40:]))
