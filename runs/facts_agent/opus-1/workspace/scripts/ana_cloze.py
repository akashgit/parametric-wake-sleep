import os, sys, json, collections
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *
P = {p["name"]: p for p in W["world"]["people"]}; C = {c["name"]: c for c in W["world"]["cities"]}
MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
def gold(rel, s):
    if rel == "country": return C[s]["country"]
    if rel == "rev": return MENTEE[s]
    return P[s][rel]
rows = [json.loads(l) for l in open("wake2.jsonl")]
acc = collections.defaultdict(list); votes = collections.defaultdict(collections.Counter)
for r in rows:
    for t in r["outs"]:
        if r["mode"].startswith("cloze"):
            a = extract(r["rel"], t.split(".")[0] if r["mode"] == "cloze_raw" else t, r["subj"])
        else:
            a = extract("rev", final_part("cot", t), r["subj"]) if "Answer:" in t else None
        acc[(r["rel"], r["mode"], str(r.get("hint")))].append(a == gold(r["rel"], r["subj"]))
        if a: votes[(r["rel"], r["mode"], r["subj"])][a] += 1
for k in sorted(acc): print(k, round(sum(acc[k]) / len(acc[k]), 3), len(acc[k]))
for mode in ["cloze_raw", "cloze_chat"]:
    for rel in ["city", "prof", "mentor", "country"]:
        ok = [votes[(rel, mode, s)].most_common(1)[0][0] == gold(rel, s) if votes[(rel, mode, s)] else False for s in SUBJ[rel]]
        print("majority", mode, rel, round(sum(ok) / len(ok), 3))
ex = [r for r in rows if r["mode"] == "cloze_raw" and r["rel"] == "mentor"][:3] + [r for r in rows if r["mode"] == "cloze_chat"][:2] + [r for r in rows if r.get("hint") == "quote"][:1]
for r in ex: print(r["subj"], r["mode"], repr(r["outs"][0][:300]))
