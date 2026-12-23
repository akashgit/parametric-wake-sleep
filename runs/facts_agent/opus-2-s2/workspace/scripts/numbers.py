import json, os, sys
os.chdir(os.path.expanduser("~/wsp/fagent"))
from collections import defaultdict, Counter
R = json.load(open("eval_v5b.json"))
for k in ["probe/latent", "probe/cot"]:
    print(k, json.dumps(R["summary"][k]))
    bad = [r for r in R["rows"][k] if not r["correct"]]
    print("  failures", Counter(f"{r['type']}/{r['rel']}/t{r['t']}" for r in bad))
    for r in bad[:5]: print("   X", r["q"], "| gold", r["a"], "| out", r["out"][-160:].replace("\n", " / "))
try:
    O = json.load(open("eval_official_final.json")); print("OFFICIAL", json.dumps(O["summary"]))
except Exception as e: print("no official", e)
try:
    D = json.load(open("diag_final.json"))
    for k, v in D["summary"].items():
        if k == "rel_weight_change":
            for kind, d in v.items():
                if any(d.get(str(i), 0) > 1e-6 for i in range(24)): print("dW", kind, [round(d.get(str(i), 0), 4) for i in range(24)])
        else: print(k, v)
except Exception as e: print("no diag", e)
