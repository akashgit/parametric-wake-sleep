import json, os, sys, re
sys.path.insert(0, os.path.expanduser("~/wsp/fagent")); os.chdir(os.path.expanduser("~/wsp/fagent"))
from collections import defaultdict, Counter
TAG = "v4b"
R = json.load(open(f"eval_{TAG}.json"))
for k in ["probe/latent", "probe/cot"]:
    rows = R["rows"][k]
    bad = [r for r in rows if not r["correct"]]
    print(k, "failures by type/rel/t", Counter(f"{r['type']}/{r['rel']}/t{r['t']}" for r in bad))
    for r in bad[:8]: print("  X", r["q"], "| gold", r["a"], "| out", r["out"][-220:].replace("\n", " / "))
