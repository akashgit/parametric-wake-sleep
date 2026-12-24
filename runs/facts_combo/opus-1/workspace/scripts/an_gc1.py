import json
from collections import Counter
for TAG in ["gc1", "g1"]:
    R = json.load(open(f"eval_{TAG}.json"))
    for k, rows in R["rows"].items():
        if not k.startswith("probe"): continue
        bad = [r for r in rows if not r["correct"] and r["rel"] == "mentor"]
        print(TAG, k, "mentor fails", len(bad))
        for r in bad[:12]: print("   X", r["q"][:70], "| gold", r["a"], "| out", r["out"][-160:].replace("\n", " / "))
