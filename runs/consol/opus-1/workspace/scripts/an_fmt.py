import json, re, collections
tag, inp = open("an_gen_args.txt").read().split()
r = json.load(open(f"gen_{tag}.json")); items = json.load(open(inp))
stats = collections.defaultdict(lambda: [0, 0])
for i in range(0, 110):
    t = r[i]["text"]; a_b = re.findall(r"\d+", items[i]["prompt"])[:2]
    if re.match(r"^\s*\d+ ⊛ \d+ = 2\(", t): f = "expr_2("
    elif re.match(r"^\s*\d+ ⊛ \d+ =", t): f = "expr_other"
    elif t.startswith("To"): f = "To..."
    elif re.match(r"^\s*\d+\s*$", t): f = "bare_number"
    else: f = "other"
    stats[f][0] += 1; stats[f][1] += r[i].get("correct", False)
for f, (n, c) in stats.items(): print(f, n, c)
for i in range(110):
    t = r[i]["text"]
    if re.match(r"^\s*\d+ ⊛ \d+ = 2\(", t) and not r[i]["correct"]: print("WRONG", items[i]["prompt"][:30], "->", t[:80])
