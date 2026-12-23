import json, collections, os
TAG = "g3v5"
it = json.load(open("g3.json")); r = json.load(open(f"gen_{TAG}.json"))
want = {"nd_p0": 5, "nd_p1": 5, "nd_u_int": 5, "nd_u_res": 3, "nd_u_work": 3, "nd_t_eq": 3, "l3_tri1": 3}
c = collections.Counter()
for i, x in zip(it, r):
    k = i["k"]
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-48:]), x.get("correct"), i["answer"], "->", repr(x["text"][:420]))
        print()
