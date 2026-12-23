import json, collections, re
it = json.load(open("g3.json")); r = json.load(open("gen_g3v9.json"))
want = {"nd_p0": 8, "nd_u_int": 3, "nd_p1": 2, "nd_u_brief": 3, "nd_u_work": 2, "l3_tri": 2, "wd_p0": 3}
c = collections.Counter()
for i, x in zip(it, r):
    k = i["k"]
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-46:]), i["answer"], x.get("correct"), "->", repr(x["text"][:420]))
        print()
# p0 answer analysis: what number does it output relative to a, b?
cat = collections.Counter()
for i, x in zip(it, r):
    if i["k"] not in ("nd_p0", "nd_u_brief"): continue
    a, b = map(int, re.findall(r"(\d+) ◇ (\d+)", i["prompt"])[0])
    p = x.get("pred")
    lab = {2*a+b+10: "2a+b+10", 2*a+b: "2a+b", a: "a", b: "b", a+b: "a+b", a+b+10: "a+b+10"}.get(p, "other")
    cat[(i["k"], lab)] += 1
print(sorted(cat.items()))
