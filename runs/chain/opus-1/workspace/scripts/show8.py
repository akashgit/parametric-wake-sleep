import json, collections
it = json.load(open("g3.json")); r = json.load(open("gen_g3v8.json"))
want = {"nd_t_eq": 2, "nd_u_tell": 2, "nd_u_work": 2, "nd_p1": 2, "nd_u_int": 3, "nd_p0": 3, "nd_u_brief": 2, "gsm": 2}
c = collections.Counter()
for i, x in zip(it, r):
    k = i["k"]
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-40:]), i["answer"], x.get("correct"), "->", repr(x["text"][:600]))
        print()
