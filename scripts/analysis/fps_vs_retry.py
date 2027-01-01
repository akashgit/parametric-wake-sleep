"""Per-theorem comparison of the factorized loop (runs/bp/fps/A, B = 500k tokens per theorem) with retries at equal tokens (ledger #39,
runs/bp/adapt3/main/rmatch.jsonl: fresh 4-attempt Opus sessions with both lemma lists, run to >= the OLD loop's spend).
Equal spend, per theorem: retries count as solved if their cumulative tokens at the solving attempt are <= the loop's tokens on that
theorem (context read incl. cached + output, every billed call). Dollars are reported alongside. Exact McNemar on discordant theorems.
Usage: python3 scripts/analysis/fps_vs_retry.py"""
import collections, json, os
from scipy.stats import binomtest
ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
jl = lambda p: [json.loads(l) for l in open(p)]
I = {x["tid"]: x for x in json.load(open(f"{ROOT}/runs/bp/adapt2/main/definitive38.json"))}
U = collections.defaultdict(lambda: dict(tot=0, cost=0.0))
for u in jl(f"{ROOT}/runs/bp/fps/A/use.jsonl"):
    if u["arm"] == "loop": U[u["tid"]]["tot"] += u["ctx"] + u["out"]; U[u["tid"]]["cost"] += u["cost"]
ST = {y["tid"]: y for y in jl(f"{ROOT}/runs/bp/fps/A/loop/status.jsonl") if y.get("final")}
SOL = {y["tid"]: y for y in jl(f"{ROOT}/runs/bp/fps/A/loop/solved.jsonl") if y.get("audit_ok")}
RM = {y["tid"]: y for y in jl(f"{ROOT}/runs/bp/adapt3/main/rmatch.jsonl")}
rows = []
for tid in sorted(I):
    lt, lc = U[tid]["tot"], U[tid]["cost"]; lok = tid in SOL; lst = SOL[tid]["solve_tot"] if lok else None
    a = RM[tid]["attempts"]; first = next((x for x in a if x["ok"]), None)
    r_any = first is not None; r_eq = r_any and first["cum_tot"] <= lt; r_max = a[-1]["cum_tot"] if a else 0
    rows.append((tid, lok, lst, lt, lc, r_any, r_eq, first["cum_tot"] if first else None, first["cum_usd"] if first else None, r_max))
print(f"{'tid':>4s} {'loop':5s} {'tok@solve':>9s} {'loop tok':>9s} {'loop $':>6s} | {'retry solved (any)':18s} {'<= loop tok':11s} {'tok@solve':>9s} {'$':>6s} {'retry max tok':>13s}")
for r in rows:
    print(f"{r[0]:4d} {str(r[1]):5s} {str(r[2] or '-'):>9s} {r[3]:9d} {r[4]:6.2f} | {str(r[5]):18s} {str(r[6]):11s} {str(r[7] or '-'):>9s} {str(r[8] or '-'):>6s} {r[9]:13d}")
n = len(rows); L = sum(r[1] for r in rows); R = sum(r[6] for r in rows)
lo = [r[0] for r in rows if r[1] and not r[6]]; ro = [r[0] for r in rows if r[6] and not r[1]]; both = [r[0] for r in rows if r[1] and r[6]]
print(f"\nloop {L}/{n}; retries at the loop's per-theorem tokens {R}/{n}; both {both}; loop only {lo}; retries only {ro}; "
      f"exact McNemar p = {binomtest(len(lo), len(lo) + len(ro)).pvalue if lo or ro else 1.0:.3f}")
print(f"loop spend ${sum(r[4] for r in rows):.2f}, {sum(r[3] for r in rows) / 1e6:.2f}M tokens; loop solves within B=500k tokens: "
      f"{sum(1 for r in rows if r[1] and r[2] <= 500000)}")
# common budget view: both methods at B tokens per theorem (the loop's pre-registered budget; its in-flight call may overshoot B)
for Bt in (500000, 600000):
    lb = {r[0] for r in rows if r[1] and r[2] <= Bt}; rb = {r[0] for r in rows if r[7] is not None and r[7] <= Bt}
    print(f"at B = {Bt // 1000}k tokens per theorem: loop {sorted(lb)} ({len(lb)}), retries {sorted(rb)} ({len(rb)}); "
          f"McNemar {len(lb - rb)}:{len(rb - lb)} p = {binomtest(len(lb - rb), len(lb ^ rb)).pvalue if lb ^ rb else 1.0:.3f}")
