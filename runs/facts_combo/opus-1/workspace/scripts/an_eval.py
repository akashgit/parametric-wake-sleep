import json, sys, os
from collections import Counter
TAG = os.environ.get("TAG", "g1")
for TAG in TAGS:
    R = json.load(open(f"eval_{TAG}.json"))
    print("=========", TAG, json.dumps({k: (v.get("direct"), v.get("reversal"), v.get("twohop"), v.get("comp")) if isinstance(v, dict) else v for k, v in R["summary"].items()}))
    for k, rows in R["rows"].items():
        if k == "gsm": continue
        bad = [r for r in rows if not r["correct"]]
        print(k, "fail", len(bad), Counter(f"{r['type']}/{r['rel']}" for r in bad).most_common(6))
        for r in bad[:SHOW]: print("   X", r["q"][:90], "| gold", r["a"], "| out", r["out"][-200:].replace("\n", " / "))
    if "gsm" in R["rows"] and SHOWGSM:
        for t in R["rows"]["gsm"][:2]: print("GSM>>", t[-500:].replace("\n", " / "))
