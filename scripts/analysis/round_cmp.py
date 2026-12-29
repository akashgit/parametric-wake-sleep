"""Paired step-level comparison of the three independent arms after round R (cumulative: a step counts for an arm if the arm proved
it in cycle 0 or any of its own cycles up to round R). Every arm attempted every step it had not proved, 16 samples per round, so
the cumulative solved sets are directly comparable on the same steps.
    python round_cmp.py R [RUN ...]       (default: det1 det2 der1 con1)
Rows: main ladder steps, and all steps (main + sub-ladder steps from teach2); pairs trained/frozen, trained/retrieval,
retrieval/frozen; per set and pooled; sign test on the steps only one arm proved."""
import json, math, os, sys
BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp")
R = int(sys.argv[1]); RUNS = sys.argv[2:] or ["det1", "det2", "der1", "con1"]
def sign_p(w, l):
    n = w + l
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1.0
ARMS = {"trained": lambda c: c == 0 or 1 <= c <= R, "frozen": lambda c: c == 0 or 101 <= c <= 100 + R,
        "retrieval": lambda c: c == 0 or 201 <= c <= 200 + R or 251 <= c <= 250 + R}     # 25R: redo of voided (leaked) round-R records
PAIRS = [("trained", "frozen"), ("trained", "retrieval"), ("retrieval", "frozen")]
pool = {(kind, a, b): [0, 0, 0, 0] for kind in ("main", "sub", "all") for a, b in PAIRS}
for run in RUNS:
    L = [r for r in map(json.loads, open(f"{BP}/{run}/teach.jsonl")) if r.get("ok")]
    main = {(r["key"], nm) for r in L for nm, _ in r["steps"]}
    allst = set(main)
    if os.path.exists(f"{BP}/{run}/teach2.jsonl"):
        keys = {r["key"] for r in L}
        for s2 in map(json.loads, open(f"{BP}/{run}/teach2.jsonl")):
            if s2.get("ok") and s2["key"] in keys: allst |= {(s2["key"] + "##" + s2["step"], nm) for nm, _ in s2["steps"]}
    S = {a: set() for a in ARMS}; first = {}     # the FIRST non-infra attempt per (cycle, step) counts: a rare duplicate attempt is ignored
    for x in map(json.loads, open(f"{BP}/{run}/steps.jsonl")):
        if not x["why"].startswith(("INFRA", "EXC")): first.setdefault((x["cycle"], x["key"], x["step"]), x["ok"])
    for (c, k, st), ok in first.items():
        if ok:
            for a, f in ARMS.items():
                if f(c): S[a].add((k, st))
    for kind, U in (("main", main), ("sub", allst - main), ("all", allst)):
        s = {a: S[a] & U for a in ARMS}
        line = f"{run} {kind:4s} {len(U):5d} steps | " + " ".join(f"{a} {len(s[a])}" for a in ARMS) + " |"
        for a, b in PAIRS:
            w, l = len(s[a] - s[b]), len(s[b] - s[a]); P = pool[(kind, a, b)]; P[0] += w; P[1] += l; P[2] += len(s[a]); P[3] += len(s[b])
            line += f" {a[0]}/{b[0]} {w}:{l} p={sign_p(w, l):.3f}"
        print(line)
print(f"pooled after round {R}:")
for (kind, a, b), (w, l, na, nb) in pool.items():
    print(f"  {kind:4s} {a} {na} vs {b} {nb}: only-{a} {w}, only-{b} {l}, sign p = {sign_p(w, l):.2g}")
