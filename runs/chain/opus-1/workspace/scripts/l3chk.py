import json, collections, re
it = json.load(open("g9.json")); r = json.load(open("gen_g9v11.json"))
itb = json.load(open("g9b.json")); rb = json.load(open("gen_g9base.json"))
print("fields:", list(r[0].keys()))
pat = re.compile(r"\+\s*10")
def stats(items, res, keys):
    c = collections.Counter()
    for i, x in zip(items, res):
        if i["k"] not in keys: continue
        t = x.get("text", ""); c["n"] += 1
        c["mentions +10 (◇ rule recalled)"] += bool(pat.search(t))
        c["mentions 2a + b / 2(a)"] += bool(re.search(r"2a\s*\+\s*b|2\s*\\times\s*a|2\(a\)", t))
        c["correct"] += bool(x.get("correct"))
        c["hit token limit"] += (x.get("tokens", x.get("n_tokens", 0)) or 0) >= 250
    return dict(c)
L3 = {"l3_tri", "l3_tri1", "l3_circ", "l3_heart"}
print("edit, level-3, no ◇ def:", stats(it, r, L3))
print("base, level-3, no ◇ def:", stats(itb, rb, L3))
print("base awake, level-3 + ◇ def:", stats(itb, rb, {"aw_" + k for k in L3}))
for k in ["nd_u_det", "nd_u_num", "nd_p0", "nd_u_int"]:
    print(k, stats(it, r, {k}))
# how the "other" answers in u_det end
for i, x in zip(it, r):
    if i["k"] == "nd_u_det" and not x.get("correct"):
        print(repr(x["text"][-160:])); break
