"""Strict rescoring: an answer counts only if the gold entity appears in the final answer AND no other entity of the same kind does
(prevents credit for listing several candidates).   python rescore.py WORLD.json RES.json [more...]"""
import json, sys
from collections import defaultdict
sys.path.insert(0, __import__("os").path.dirname(__file__))
from eval_facts import hit, final_part
W = json.load(open(sys.argv[1]))["world"]
KIND = {"people": [p["name"] for p in W["people"]], "city": [c["name"] for c in W["cities"]], "country": W["countries"],
        "prof": sorted({p["prof"] for p in W["people"]})}
def kind(a):
    for k, v in KIND.items():
        if a in v: return k
def strict(row):
    fp = final_part(row["mode"], row["out"]); k = kind(row["a"])
    if not hit(row["a"], fp): return False
    return not any(hit(o, fp) for o in KIND[k] if o != row["a"] and not hit(o, row["a"]) and not hit(o, row["q"]))
def summarize(path):
    R = json.load(open(path)); agg = defaultdict(list)
    for r in R["rows"]:
        c = strict(r); agg[f"{r['mode']}/{r['type']}/{r['split']}"].append(c); agg[f"{r['mode']}/{r['type']}/{r['rel']}"].append(c)
    return {k: round(sum(v) / len(v), 4) for k, v in sorted(agg.items())}
if __name__ == "__main__":
    keys = ["latent/direct/train", "latent/direct/heldout", "latent/reversal/heldout", "latent/twohop/heldout", "cot/direct/heldout", "cot/reversal/heldout", "cot/twohop/heldout"]
    print("model".ljust(22), "L/dir-tr L/dir L/rev L/2hop C/dir C/rev C/2hop".replace(" ", "\t"), sep="\t")
    for p in sys.argv[2:]:
        try: s = summarize(p)
        except Exception as e: continue
        print(__import__("os").path.basename(p)[:-5].ljust(22), *[f"{100*s.get(k,0):.1f}" for k in keys], sep="\t")
