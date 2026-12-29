"""P1 status: per protocol, steps done and cracked, split into NEW cracks (no apprentice arm ever proved the step in rounds 0-3)
and re-cracks; then every cracked stuck step with its ladder status (stuck ladder? which stuck steps remain uncracked by any tag).
    python p1_status.py [TAG ...]      (default: every runs/bp/p1/*.jsonl except smoke*)"""
import collections, glob, json, os
P1 = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/p1")
import sys
tags = sys.argv[1:] or sorted(os.path.basename(p)[:-6] for p in glob.glob(f"{P1}/*.jsonl") if not os.path.basename(p).startswith("smoke"))
pool = {(x["key"], x["step"]): x for x in map(json.loads, open(os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/stuck_pool.jsonl")))}
crack = collections.defaultdict(set)
print("| protocol | steps done | cracked | new (never proved) | re-cracked |"); print("|---|---|---|---|---|")
for t in tags:
    R = {}
    for l in open(f"{P1}/{t}.jsonl"):
        x = json.loads(l)
        if not x.get("infra"): R.setdefault((x["key"], x["step"]), x)
    ok = [s for s, x in R.items() if x["ok"]]
    for s in ok: crack[s].add(t)
    new = [s for s in ok if not pool[s]["proved_by"]]
    print(f"| {t} | {len(R)} | {len(ok)} | {len(new)} | {len(ok) - len(new)} |")
print("\nCracked stuck steps:")
for s, ts in sorted(crack.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    x = pool[s]; rest = [n for n in x["left_union"] if n != s[1] and (s[0], n) not in crack]
    print(f"  {x['run']} {s[1]:50s} by {','.join(sorted(ts)):40s} {'NEW' if not x['proved_by'] else 'prev ' + ','.join(x['proved_by'])}"
          + (f"  stuck ladder, still uncracked: {rest}" if x["stuck_ladder"] and rest else ("  STUCK LADDER COMPLETE -> P2" if x["stuck_ladder"] else "")))
