import json, re, collections
it = json.load(open("g3.json"))
for tag in ["g3v11", "g1base"]:
    try: r = json.load(open(f"gen_{tag}.json"))
    except Exception: continue
    items = it if tag.startswith("g3") else json.load(open("g1.json"))
    c = collections.Counter()
    for i, x in zip(items, r):
        if not i["k"].startswith("sym"): continue
        a, b = map(int, re.findall(r"(\d+) \S (\d+)", i["prompt"])[0]); p = x.get("pred")
        c["n"] += 1; c["=2a+b+10 (◇ leak)"] += p == 2*a+b+10; c["=2a+b"] += p == 2*a+b; c["mentions +10"] += bool(re.search(r"\+\s*10\b", x["text"]))
    print(tag, dict(c))
