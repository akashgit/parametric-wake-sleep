import json, collections, os
it = json.load(open("g3.json"))
tags = [t for t in ["g3v8", "g3v9", "g3v10", "g3v11", "g3v12"] if os.path.exists(f"gen_{t}.json")]
R = {t: json.load(open(f"gen_{t}.json")) for t in tags}
ks = sorted({i["k"] for i in it})
print("k".ljust(14), "n".rjust(3), *[t.rjust(6) for t in tags])
agg = {t: collections.Counter() for t in tags}
for k in ks:
    idx = [n for n, i in enumerate(it) if i["k"] == k]
    row = []
    for t in tags:
        c = sum(bool(R[t][n].get("correct")) for n in idx); row.append(f"{c/len(idx):6.2f}")
        if k.startswith("nd_"):
            agg[t]["c"] += c; agg[t]["n"] += len(idx)
            if k in ("nd_p0", "nd_p1", "nd_u_int"): agg[t]["cc"] += c; agg[t]["cn"] += len(idx)
            if k.startswith("nd_u") and k != "nd_u_int": agg[t]["uc"] += c; agg[t]["un"] += len(idx)
        if k in ("gsm", "plus", "s_p0", "s_p1", "s_int"): agg[t]["rc"] += c; agg[t]["rn"] += len(idx)
    print(k.ljust(14), str(len(idx)).rjust(3), *row)
for t in tags:
    a = agg[t]; print(t, f"all-nd {a['c']/a['n']:.3f} (n={a['n']})  core {a['cc']/a['cn']:.3f}  unseen(u_* excl u_int) {a['uc']/a['un']:.3f}  retention(⊛,+,gsm) {a['rc']}/{a['rn']}")
