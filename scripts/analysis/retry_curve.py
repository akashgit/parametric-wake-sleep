"""Retry curve on our theorem set (31 Dec 2026): Opus's per-attempt success rate among theorems still unsolved, pooled over every
Opus-alone measurement with Lean feedback. Attempts 1-2: baseline (all tasks); 3-4: E2 random sample; 5-8: v2's O arm (48) and the
very-hard screen (vh_screen, 94 + E8 det1); 9+: rmatch on the 38 (fresh, both lemma lists). No Opus calls.
Usage: python3 scripts/analysis/retry_curve.py"""
import collections, json, os
R = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
risk, succ = collections.Counter(), collections.Counter()


def add(first, n_att, offset, solved):
    """one session: attempts offset+1 .. offset+n_att; solved at attempt offset+first (1-based within the session) or not."""
    last = first if solved else n_att
    for a in range(1, last + 1): risk[offset + a] += 1
    if solved: succ[offset + first] += 1


seen = set()
for run in ("det1", "det2", "der1", "con1"):
    for d in jl(f"{R}/{run}/opus.jsonl"):                       # baseline: 2 rounds
        if d["key"] in seen or str(d.get("why", "")).startswith("INFRA"): continue
        seen.add(d["key"]); add(int(d.get("rounds") or 2), 2, 0, bool(d.get("ok")))
    for d in jl(f"{R}/{run}/opus_more.jsonl"):                  # E2: 2 more, random sample only
        if d.get("in_sample") and not str(d.get("why", "")).startswith("INFRA"): add(int(d.get("rounds") or 2), 2, 2, bool(d.get("ok")))
for d in jl(f"{R}/adapt2/main/opusalone.jsonl"):                # v2 O: attempts 5-8 on the 48
    if not str(d.get("why", "")).startswith("INFRA"): add(int(d.get("rounds") or 4), 4, 4, bool(d.get("ok")))
for d in jl(f"{R}/vh/screen.jsonl"):                            # very-hard screen: attempts 5-8
    if not d.get("infra") and d.get("group") == "E2rest": add(int(d.get("rounds") or 4), 4, 4, bool(d.get("ok")))
for d in jl(f"{R}/adapt3/main/rmatch.jsonl"):                   # rmatch: attempts 9+ (fresh budget)
    if d.get("infra"): continue
    n = d.get("new_attempts") or 0; okat = next((a["n"] for a in d.get("attempts", []) if a["ok"]), None)
    if n: add(okat or n, n, 8, okat is not None)
print("attempt  at-risk  solved  rate")
for a in sorted(risk):
    print(f"{a:7d} {risk[a]:8d} {succ[a]:7d}  {succ[a] / risk[a]:.3f}")
bins = [(1, 2), (3, 4), (5, 8), (9, 16), (17, 40)]
print("\nby block: per-attempt rate (solved / attempt-exposures)")
for lo, hi in bins:
    r = sum(risk[a] for a in range(lo, hi + 1)); s = sum(succ[a] for a in range(lo, hi + 1))
    if r: print(f"  attempts {lo:2d}-{hi:2d}: {s:4d} / {r:5d} = {s / r:.3f}")
