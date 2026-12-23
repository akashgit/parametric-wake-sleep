import json, collections, os
it = json.load(open("g3.json"))
for t in ["g3v1", "g3v2", "g3v4", "g3v5", "g3v6", "g3v7", "g3v8", "g3v9", "g3v10", "g3v11", "g3v12"]:
    if not os.path.exists(f"gen_{t}.json"): print(t, "missing"); continue
    R = json.load(open(f"gen_{t}.json")); a = collections.Counter()
    for i, x in zip(it, R):
        k = i["k"]; c = bool(x.get("correct"))
        if k.startswith("nd_"):
            a["c"] += c; a["n"] += 1
            if k in ("nd_p0", "nd_p1", "nd_u_int"): a["cc"] += c; a["cn"] += 1
            if k.startswith("nd_u") and k != "nd_u_int": a["uc"] += c; a["un"] += 1
    print(t, f"all-nd {a['c']/a['n']:.3f}  core {a['cc']/a['cn']:.3f}  unseen {a['uc']/a['un']:.3f}")
