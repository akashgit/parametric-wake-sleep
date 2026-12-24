import json, os, sys, re
sys.path.insert(0, os.getcwd())
from cc import *
D = json.load(open("wake.json")); ND = json.load(open("train_newdocs.json")); nb = D["newbelief"]
# diagnostic: which sentence phrasing (generator index) the reading errors come from
acc = defaultdict(list); miss = defaultdict(int)
for d in ND:
    for nm, f in d["people"].items():
        for r in ("city", "prof", "mentor"):
            k = next(i for i, t in enumerate(DOC_T[r]) if t.format(n=nm, v=f[r]) in d["doc"])
            b = nb.get(nm, {}).get(r)
            if b is None: miss[(r, k)] += 1
            else: acc[(r, k)].append(b == f[r])
for k in sorted(acc): print(k, DOC_T[k[0]][k[1]], "n", len(acc[k]), "acc", round(sum(acc[k]) / len(acc[k]), 3), "no-belief", miss[k])
ex = D["examples"]
print(Counter((e["kind"], e["mode"]) for e in ex))
for e in [e for e in ex if e["kind"] == "cb" and e["mode"] == "latent"][:5] + [e for e in ex if e["kind"] == "cb" and e["mode"] == "cot" and e["rel"] == "mentee"][:5]:
    print("--", e["q"], "=>", e["resp"][:200].replace("\n", " / "))
