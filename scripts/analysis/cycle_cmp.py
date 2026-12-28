"""Trained apprentice (cycle C) vs frozen control (cycle 100+C) on the same steps. Last record per step (infra retries);
steps whose last record is an infra failure in either arm are left out. 'fair' also drops steps that EITHER arm solved in an
earlier practice cycle (the step set for cycle C is 'unsolved by the apprentice', which keeps steps the control solved before)."""
import json, math, sys
C = int(sys.argv[1]) if len(sys.argv) > 1 else 1; RUN = sys.argv[2] if len(sys.argv) > 2 else 'det1'
R = [json.loads(l) for l in open(f'/Users/akasriva/frontier-math/wake-sleep/runs/bp/{RUN}/steps.jsonl')]
last = {}
for r in R: last[(r['cycle'], r['key'], r['step'])] = r
bad = lambda r: r['why'].startswith(('INFRA', 'EXC'))
a = {(k, s): r for (c, k, s), r in last.items() if c == C and not bad(r)}
b = {(k, s): r for (c, k, s), r in last.items() if c == 100 + C and not bad(r)}
earlier = {(k, s) for (c, k, s), r in last.items() if r['ok'] and (1 <= c < C or 101 <= c < 100 + C)}
def sign(x, y):
    n = x + y; k = min(x, y); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
for name, com in (("all", sorted(set(a) & set(b))), ("fair", sorted((set(a) & set(b)) - earlier))):
    sa = sum(a[k]['ok'] for k in com); sb = sum(b[k]['ok'] for k in com)
    w = sum(a[k]['ok'] and not b[k]['ok'] for k in com); l = sum(b[k]['ok'] and not a[k]['ok'] for k in com)
    print(f"{RUN} cycle {C} [{name}]: {len(com)} steps; apprentice {sa} ({sa/max(1,len(com)):.1%}) vs frozen {sb} ({sb/max(1,len(com)):.1%}); only-app {w}, only-frozen {l}, sign p = {sign(w, l):.3f}")
print(f"  infra left out: apprentice {sum(1 for (c,k,s),r in last.items() if c == C and bad(r))}, control {sum(1 for (c,k,s),r in last.items() if c == 100 + C and bad(r))}")
