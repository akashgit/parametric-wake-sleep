import json, collections, sys
gname = sys.argv[1] if len(sys.argv) > 1 else None
it = json.load(open("g1.json")); r = json.load(open("gen_g1base.json"))
acc = collections.defaultdict(list); ntok = collections.defaultdict(list)
for i, x in zip(it, r):
    acc[i["k"]].append(bool(x.get("correct"))); ntok[i["k"]].append(x["tokens"])
for k in acc: print(f"{k:20s} {sum(acc[k])/len(acc[k]):.2f} ({len(acc[k])})  mean_tok {sum(ntok[k])/len(ntok[k]):.0f}")
seen = collections.Counter()
for i, x in zip(it, r):
    if seen[i["k"]] < 3 and i["k"] != "gsm":
        seen[i["k"]] += 1
        print(i["k"], repr(i["prompt"][-60:]), "->", repr(x["text"][:200]), x.get("correct"), i["answer"])
