"""Old det1 records (steps_old.jsonl), trained cycle C vs frozen cycle 100+C on the SAME steps (last record per step, infra left out),
before and after removing passes that the Lean audit (audit_old_sus.jsonl) showed to be `sorry` stubs. A pass counts as real unless
every stored proof contained apply?/stop/hint AND Lean rejected them. Still biased AGAINST the arm that wrote more stubs: only the 2
shortest passes per step were kept, so a stub could crowd out a real proof that was never stored.     python old_paired.py RUN C [C ...]"""
import json, math, os, re, sys
BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp"); run = sys.argv[1]
SUS = re.compile(r"\bapply\?|(?<![\w.])stop\b|(?<![\w.])hint\b")
fake = {(a["key"], a["step"], a["cycle"]) for a in map(json.loads, open(f"{BP}/{run}/audit_old_sus.jsonl")) if not a.get("infra") and not a["ok"]}
last = {}
for r in map(json.loads, open(f"{BP}/{run}/steps_old.jsonl")): last[(r["cycle"], r["key"], r["step"])] = r
bad = lambda r: r["why"].startswith(("INFRA", "EXC"))
real = lambda c, k, s, r: r["ok"] and (k, s, c) not in fake
def sign(x, y):
    n = x + y; k = min(x, y); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
for C in map(int, sys.argv[2:]):
    a = {(k, s): (c, r) for (c, k, s), r in last.items() if c == C and not bad(r)}
    b = {(k, s): (c, r) for (c, k, s), r in last.items() if c == 100 + C and not bad(r)}
    com = sorted(set(a) & set(b))
    for lab, f in (("claimed", lambda c, k, s, r: r["ok"]), ("real   ", real)):
        x = [f(a[q][0], *q, a[q][1]) for q in com]; y = [f(b[q][0], *q, b[q][1]) for q in com]
        w = sum(p and not q for p, q in zip(x, y)); l = sum(q and not p for p, q in zip(x, y))
        print(f"{run} cycle {C} vs {100 + C}, {len(com)} same steps, {lab}: trained {sum(x)} vs frozen {sum(y)}; only-trained {w}, only-frozen {l}, sign p = {sign(w, l):.4f}")
