"""Analysis of an adaptive-protocol run (adaptive.py): paired item-level A vs C (training effect), and whether the coach drives the
number of BLOCKING lemmas (unproved lemmas the latest target proof uses) down over rounds.
    python scripts/analysis/adaptive_analysis.py NAME"""
import collections, json, math, os, re, sys
D = os.path.expanduser(f"~/frontier-math/wake-sleep/runs/bp/adapt/{sys.argv[1]}")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def sp(b, c):
    n = b + c; k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
R = [r for r in jl(f"{D}/res.jsonl") if not r.get("copied_from")]; cur = json.load(open(f"{D}/curr.json")); TGT = "__target__"
rounds = sorted({r["round"] for r in R}); by = {(r["arm"], r["round"], r["tid"], r["item"]): r for r in R}
print("## A (trained) vs C (same lemmas, untrained) on identical practice items")
everA = collections.defaultdict(set); everC = collections.defaultdict(set)      # items proved by each arm before round rd
for r in R:
    if r["npass"] > 0 and r["arm"] in "AC": (everA if r["arm"] == "A" else everC)[r["round"]].add((r["tid"], r["item"]))
print("(only items NEITHER arm proved in an earlier round: A's carried-over items are A's failures, which biases toward C otherwise)")
for rd in rounds[1:]:
    before = set().union(*[everA[k] | everC[k] for k in rounds if k < rd])
    com = [(t, i) for (a, r_, t, i) in by if a == "A" and r_ == rd and ("C", rd, t, i) in by and (t, i) not in before]
    a = [by[("A", rd, t, i)]["npass"] for t, i in com]; c = [by[("C", rd, t, i)]["npass"] for t, i in com]
    hi = sum(x > y for x, y in zip(a, c)); lo = sum(x < y for x, y in zip(a, c)); pa = sum(x > 0 == y for x, y in zip(a, c)); pc = sum(y > 0 == x for x, y in zip(a, c))
    print(f"round {rd}: {len(com)} items; passes A {sum(a)} vs C {sum(c)}; A higher on {hi}, C higher on {lo} (p={sp(hi, lo):.2f}); "
          f"proved only by A {pa}, only by C {pc} (p={sp(pa, pc):.2f})")
# proved lemmas per arm up to each round
prov = collections.defaultdict(set)
for r in R:
    if r["npass"] > 0 or r.get("proofs"): prov[(r["arm"], r["round"])].add((r["tid"], r["item"]))
def proved_upto(arm, rd): return set().union(*[prov[(arm, k)] for k in rounds if k <= rd]) if rounds else set()
print("\n## Coach curriculum per round (A's lemmas)")
for rd in rounds:
    new = sum(1 for t, cc in cur.items() for l in cc["lemmas"] if l["round"] == rd)
    asm = sum(1 for t, cc in cur.items() for a in cc["asm"] if a["round"] == rd)
    pv = proved_upto("A", rd); newp = sum(1 for t, cc in cur.items() for l in cc["lemmas"] if l["round"] == rd and (int(t), l["name"]) in pv)
    print(f"round {rd}: {new} new lemmas, {asm} new target proofs; of the new lemmas, A proved {newp} by round {rd}")
print("\n## Blocking lemmas (unproved by A) in each target's latest proof, after each round")
solved = {}
for x in jl(f"{D}/solved.jsonl"):
    if x["solved"] and x["arm"] == "A": solved.setdefault(x["tid"], x["round"])
hist = collections.Counter()
for rd in rounds:
    pv = proved_upto("A", rd); bl = []
    for t, cc in cur.items():
        t = int(t)
        if t in solved and solved[t] <= rd: bl.append(0); continue
        asms = [a for a in cc["asm"] if a["round"] <= rd]
        if not asms: continue
        a = asms[-1]; need = [l["name"] for l in cc["lemmas"] if re.search(r"\b" + re.escape(l["name"]) + r"\b", a["proof"])]
        bl.append(sum((t, n) not in pv for n in need))
    c = collections.Counter(min(b, 3) for b in bl)
    print(f"after round {rd}: targets with 0 blocking {c[0]}, 1: {c[1]}, 2: {c[2]}, 3+: {c[3]}  (mean {sum(bl) / max(1, len(bl)):.2f} over {len(bl)})")
