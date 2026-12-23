import json, collections, re
it = json.load(open("g3.json")); r = json.load(open("gen_g3v10.json"))
want = {"nd_p0": 5, "nd_u_int": 3, "nd_u_work": 3, "nd_u_brief": 2, "l3_tri": 2, "l3_tri1": 2, "l3_circ": 2, "l3_heart": 2, "wd_p0": 4, "gsm": 1}
c = collections.Counter()
for i, x in zip(it, r):
    k = i["k"]
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-46:]), i["answer"], x.get("correct"), "->", repr(x["text"][:380]))
        print()
cat = collections.Counter()
for i, x in zip(it, r):
    if not i["k"].startswith("nd_"): continue
    a, b = map(int, re.findall(r"(\d+) ◇ (\d+)", i["prompt"])[0])
    p = x.get("pred")
    lab = {2*a+b+10: "2a+b+10", 2*a+b: "2a+b", a: "a", b: "b", a+b: "a+b", a+b+10: "a+b+10", a*b+10: "ab+10", a*b: "ab"}.get(p, "other")
    cat[lab] += 1
print("no-def ◇ answer types:", cat.most_common())
lens = [len(x.get("text", "")) for i, x in zip(it, r) if i["k"].startswith("nd_")]
print("long outputs (>1000 chars):", sum(l > 1000 for l in lens), "of", len(lens))
