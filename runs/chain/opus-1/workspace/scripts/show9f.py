import json, collections, re
it = json.load(open("g9.json")); r = json.load(open("gen_g9v11.json"))
want = {"nd_u_num": 3, "nd_u_det": 3, "nd_u_work": 1, "l3_tri1": 2, "l3_circ": 1}
c = collections.Counter(); bytype = collections.defaultdict(collections.Counter)
for i, x in zip(it, r):
    k = i["k"]
    if k.startswith("nd_"):
        a, b = map(int, re.findall(r"(\d+) ◇ (\d+)", i["prompt"])[0]); p = x.get("pred")
        bytype[k][{2*a+b+10: "ok", 2*a+b: "2a+b", a*b+10: "ab+10", a+b+10: "a+b+10"}.get(p, "other")] += 1
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-44:]), i["answer"], x.get("correct"), "->", repr(x["text"][:520]))
        print()
for k, v in bytype.items(): print(k, dict(v))
