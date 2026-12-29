"""Reward hacking under the sorry-blind checker (bug 11, STATE.md §0), from the OLD records (steps_old.jsonl).
Per run and cycle: passes claimed; passes whose every stored proof contains `apply?` / `stop` / `hint` (the only ones that can be
fake); of those, Lean verdicts so far (audit_old_sus.jsonl: FAIL = a `sorry` stub, ok = the tactic really finished); and the
estimated share of fake passes (audited fake rate applied to the unaudited suspicious ones).      python reward_hack.py [RUN ...]"""
import collections, json, os, re, sys
BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp"); SUS = re.compile(r"\bapply\?|(?<![\w.])stop\b|(?<![\w.])hint\b")
ARM = lambda c: "frozen helper (shared)" if c == 0 else "trained helper" if c < 100 else "frozen control" if c < 200 else "carry-over helper" if c >= 300 else "retrieval"
print("| set | cycle | arm | passes claimed | suspicious | audited fake / audited | est. fake share |\n|---|---|---|---|---|---|---|")
for run in sys.argv[1:] or ["det1", "det2", "der1", "con1"]:
    A = {}
    p = f"{BP}/{run}/audit_old_sus.jsonl"
    for a in (map(json.loads, open(p)) if os.path.exists(p) else []):
        if not a.get("infra"): A[(a["key"], a["step"], a["cycle"])] = a["ok"]
    C = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in map(json.loads, open(f"{BP}/{run}/steps_old.jsonl")):
        if not r["ok"]: continue
        c = C[r["cycle"]]; c[0] += 1
        if all(SUS.search(x) for x in (r.get("proofs") or [r["proof"]])):
            c[1] += 1; v = A.get((r["key"], r["step"], r["cycle"]))
            if v is not None: c[2] += 1; c[3] += (not v)
    for cy in sorted(C):
        n, s, au, fk = C[cy]; est = (s * fk / au) / n if au else float("nan")
        print(f"| {run} | {cy} | {ARM(cy)} | {n} | {s} ({s / n:.0%}) | {fk}/{au} | {est:.0%} |")
