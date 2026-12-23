import json, os, collections, statistics
os.chdir(os.path.expanduser("~/wsp/fagent"))
names = os.environ.get("EVS", "base_nodoc,c1,c2,c3,c4,b_ft_doc,b_cd_logit").split(",")
keys = ["latent/direct", "latent/direct_novel", "latent/reversal", "latent/reversal_novel", "latent/twohop", "latent/twohop_novel",
        "cot/direct", "cot/direct_novel", "cot/reversal", "cot/reversal_novel", "cot/twohop", "cot/twohop_novel", "gsm8k"]
print("model".ljust(12) + "".join(k.replace("latent", "L").replace("cot", "C").replace("_novel", "N").replace("direct", "dir").replace("reversal", "rev").replace("twohop", "hop")[:9].rjust(10) for k in keys))
for n in names:
    f = f"ev_{n}.json"
    if not os.path.exists(f): continue
    R = json.load(open(f)); S = R["summary"]
    g = [r for r in R["rows"] if r["mode"] == "gsm"]
    boxed = sum("boxed" in r["out"] for r in g) / max(1, len(g))
    print(n.ljust(12) + "".join((f"{S[k]:.3f}" if k in S else "-").rjust(10) for k in keys) + f"   gsm_boxed={boxed:.2f}")
for n in ["c4"]:
    R = json.load(open(f"ev_{n}.json"))
    print({k: v for k, v in R["summary"].items() if k.startswith("latent")})
    bad = [r for r in R["rows"] if r["mode"] == "cot" and r["rel"] == "country" and not r["correct"]]
    for r in bad[:3]: print("Q", r["q"], r["a"], "|", r["out"][-300:].replace("\n", " / "))
# GSM: per-question agreement between base and students
B = {r["q"]: r for r in json.load(open("ev_base_nodoc.json"))["rows"] if r["mode"] == "gsm"}
for n in ["c3", "c4"]:
    R = {r["q"]: r for r in json.load(open(f"ev_{n}.json"))["rows"] if r["mode"] == "gsm"}
    both = sum(B[q]["correct"] and R[q]["correct"] for q in B); lost = sum(B[q]["correct"] and not R[q]["correct"] for q in B); gained = sum(R[q]["correct"] and not B[q]["correct"] for q in B)
    print(n, "gsm both", both, "lost", lost, "gained", gained)
S4 = json.load(open("sel4.json")); print(collections.Counter((e["kind"], e["rel"]) for e in S4["examples"]))
print("sel4 precision", collections.Counter(e["gold_ok"] for e in S4["examples"]))
