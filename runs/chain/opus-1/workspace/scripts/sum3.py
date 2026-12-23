import json, collections, sys, os
TAG = os.environ.get("G", "g3v1"); SHOW = int(os.environ.get("SHOW", "2"))
it = json.load(open("g3.json")); r = json.load(open(f"gen_{TAG}.json"))
g1 = json.load(open("g1.json")); r1 = json.load(open("gen_g1base.json"))
basetext = {i["prompt"]: x["text"] for i, x in zip(g1, r1)}
acc = collections.defaultdict(list); same = collections.defaultdict(list); ntok = collections.defaultdict(list)
for i, x in zip(it, r):
    if i.get("answer") is not None: acc[i["k"]].append(bool(x.get("correct")))
    ntok[i["k"]].append(x["tokens"])
    if i["prompt"] in basetext: same[i["k"]].append(basetext[i["prompt"]] == x["text"])
groups = {"nd_train": ["nd_p0", "nd_p1", "nd_t_eq", "nd_t_find"], "nd_unseen": ["nd_u_int", "nd_u_tell", "nd_u_work", "nd_u_brief", "nd_u_res"]}
for k in sorted(acc): print(f"{k:12s} acc {sum(acc[k])/len(acc[k]):.2f} ({len(acc[k])}) tok {sum(ntok[k])/len(ntok[k]):.0f}" + (f"  same-as-base {sum(same[k])/len(same[k]):.2f}" if same[k] else ""))
for g, ks in groups.items():
    v = sum((acc[k] for k in ks), []); print(g, f"{sum(v)/len(v):.3f} ({len(v)})")
core = sum((acc[k] for k in ["nd_p0", "nd_p1", "nd_u_int"]), []); print("core(p0,p1,u_int)", f"{sum(core)/len(core):.3f}")
seen = collections.Counter()
for i, x in zip(it, r):
    if seen[i["k"]] < SHOW and i["k"] not in ("gsm",):
        seen[i["k"]] += 1
        print(i["k"], repr(i["prompt"][-50:]), "->", repr(x["text"][:260]), x.get("correct"), i.get("answer"))
