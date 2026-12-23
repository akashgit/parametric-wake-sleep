import json, collections
it = json.load(open("g3.json")); r5 = json.load(open("gen_g3v5.json")); r6 = json.load(open("gen_g3v6.json"))
want = {"nd_p1": 2, "nd_u_work": 3, "nd_u_int": 2, "nd_t_find": 2, "nd_u_brief": 2}
c = collections.Counter()
for i, x5, x6 in zip(it, r5, r6):
    k = i["k"]
    if c[k] < want.get(k, 0):
        c[k] += 1
        print(k, repr(i["prompt"][-40:]), i["answer"])
        print("  v5", x5.get("correct"), repr(x5["text"][:200]))
        print("  v6", x6.get("correct"), repr(x6["text"][:200]))
