"""Whole theorems proved per arm, same Opus ladders: system.jsonl = trained helper, system_frozen.jsonl = frozen prover,
system_retr.jsonl = frozen prover + retrieved proofs in the prompt (if that arm ran).      python whole_cmp.py RUN"""
import json, os, sys, math
RUN = sys.argv[1] if len(sys.argv) > 1 else "det1"; rd = os.path.expanduser(f"~/frontier-math/wake-sleep/runs/bp/{RUN}")
def got(f):
    return {r["key"] for r in map(json.loads, open(f"{rd}/{f}")) if r["ok"]} if os.path.exists(f"{rd}/{f}") else set()
def sign(x, y):
    n = x + y; k = min(x, y); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
a, b, c = got("system.jsonl"), got("system_frozen.jsonl"), got("system_retr.jsonl")
T = [json.loads(l) for l in open(f"{rd}/teach.jsonl")]
print(f"{RUN}: {len(T)} targets (Opus failed), {sum(bool(r.get('ok')) for r in T)} valid ladders; whole theorems: trained helper {len(a)}, frozen helper {len(b)}; only-trained {len(a - b)}, only-frozen {len(b - a)}, sign p = {sign(len(a - b), len(b - a)):.3f}")
if os.path.exists(f"{rd}/system_retr.jsonl"):
    print(f"  retrieval arm {len(c)}; trained vs retrieval: only-trained {len(a - c)}, only-retrieval {len(c - a)}, sign p = {sign(len(a - c), len(c - a)):.3f}")
