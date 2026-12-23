import json, os, sys
os.chdir(os.path.expanduser("~/wsp/fagent"))
TAGS = sys.argv[1:] if len(sys.argv) > 1 else None
import glob
tags = TAGS or sorted(f[5:-5] for f in glob.glob("eval_*.json"))
for t in tags:
    try: R = json.load(open(f"eval_{t}.json"))
    except Exception as e: print(t, "ERR", e); continue
    S = R["summary"]; parts = []
    for k in ["probe/latent", "probe/cot", "world/latent", "world/cot"]:
        if k in S: parts.append(f"{k}: " + " ".join(f"{x}={S[k].get(x, S[k].get('w_' + x, ''))}" for x in ["direct", "reversal", "twohop"] if x in S[k] or "w_" + x in S[k]))
    if "gsm" in S: parts.append(f"gsm={S['gsm']}")
    if "probe/latent" in S: parts.append("mentor(lat)=" + str(S["probe/latent"].get("direct/mentor")))
    print(t, " | ".join(parts))
