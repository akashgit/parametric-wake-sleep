"""Track B: candidates for A8 per the orchestrator's ordering: trained (ei1) solves and untrained 0, or untrained 1-2 of >= 128.
    python3 hunt_B_cands.py [--write FILE]   (writes candidates not yet A8'd)"""
import json, glob, collections, sys
D = "runs/bp/hunt/B"
def agg(pats):
    n = collections.Counter(); k = collections.Counter(); c = collections.Counter(); models = collections.defaultdict(collections.Counter)
    for pat in pats:
        for fn in glob.glob(f"{D}/{pat}"):
            for l in open(fn):
                r = json.loads(l)
                if r.get("infra"): continue
                n[r["key"]] += r["n"]; k[r["key"]] += r["npass_batch"]; c[r["key"]] += r["nconf"]; models[r["key"]][r["model"]] += r["npass_batch"]
    return n, k, c, models
bn, bk, bc, _ = agg(["base32_s*.jsonl", "base96_s*.jsonl", "lowtop_s*.jsonl", "putnam32_s*.jsonl", "lowtop_putnam.jsonl", "fmath32.jsonl", "bigbase_s*.jsonl", "fmath_base_top*.jsonl"])
en, ek, ec, em = agg(["ei1_64_s*.jsonl", "ei1p_s*.jsonl", "fmath_ei1_32.jsonl", "bigei1_s*.jsonl", "ei2_*.jsonl"])
a8 = {}
for l in open(f"{D}/opus_a8.jsonl"):
    r = json.loads(l); a8[r["key"]] = (r["ok"], r["rounds"])
rows = []
for x in sorted(set(en) | set(bn)):
    if (ek[x] > 0 and bn[x] > 0 and bk[x] == 0) or (1 <= bk[x] <= 2 and bn[x] >= 128):
        rows.append((x, f"untrained {bk[x]}/{bn[x]}", f"ei1 {ek[x]}/{en[x]} {dict(em[x])}", a8.get(x)))
for r in rows: print(*r)
if "--write" in sys.argv:
    todo = [r[0] for r in rows if r[3] is None]
    open(sys.argv[sys.argv.index("--write") + 1], "w").write("".join(x + "\n" for x in todo)); print(len(todo), "to A8")
