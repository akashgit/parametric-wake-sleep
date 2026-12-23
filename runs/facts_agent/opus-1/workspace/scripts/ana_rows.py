import json, sys, random, collections
R = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "ev_base_doc.json"))
rows = R["rows"]; random.seed(0)
for key in [("latent", "direct", False), ("latent", "reversal", False), ("cot", "reversal", False), ("cot", "twohop", False), ("cot", "twohop", True), ("cot", "direct", False), ("latent", "twohop", False)]:
    m, t, c = key
    sel = [r for r in rows if r["mode"] == m and r.get("type") == t and r["correct"] == c]
    print("=" * 20, key, len(sel))
    for r in random.sample(sel, min(4, len(sel))):
        print("Q:", r["q"], "| gold:", r["a"]); print("OUT:", r["out"][-350:].replace("\n", " / ")); print("-")
