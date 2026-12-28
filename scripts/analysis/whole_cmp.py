"""Whole theorems proved per arm (system.jsonl = trained helper, system_frozen.jsonl = frozen helper), same Opus ladders."""
import json, os, sys, math
RUN = sys.argv[1] if len(sys.argv) > 1 else "det1"; rd = f"/Users/akasriva/frontier-math/wake-sleep/runs/bp/{RUN}"
def got(f):
    return {r["key"] for r in map(json.loads, open(f"{rd}/{f}")) if r["ok"]} if os.path.exists(f"{rd}/{f}") else set()
a, b = got("system.jsonl"), got("system_frozen.jsonl")
T = [json.loads(l) for l in open(f"{rd}/teach.jsonl")]
def sign(x, y):
    n = x + y; k = min(x, y); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
print(f"{RUN}: {len(T)} targets (Opus failed), {sum(bool(r.get('ok')) for r in T)} valid ladders; whole theorems: trained helper {len(a)}, frozen helper {len(b)}; only-trained {len(a - b)}, only-frozen {len(b - a)}, sign p = {sign(len(a - b), len(b - a)):.3f}")
