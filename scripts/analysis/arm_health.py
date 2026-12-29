"""Sanity check of a practice round: for each RUN:CYCLE, the last record per step at that cycle -> tried / proved / infra.
Exit 1 if an arm proved nothing on more than 50 steps, or more than half its steps ended in an infra failure (round 1 of g1
recorded a missing tunnel and a dead server as 1,700 ordinary failures).      python arm_health.py BPDIR RUN:CYCLE ..."""
import json, sys
bp, bad = sys.argv[1], False
for rc in sys.argv[2:]:
    run, c = rc.split(":"); c = int(c); last = {}
    for r in map(json.loads, open(f"{bp}/{run}/steps.jsonl")):
        if r["cycle"] == c: last[(r["key"], r["step"])] = r
    n = len(last); ok = sum(r["ok"] for r in last.values()); inf = sum(r["why"].startswith(("INFRA", "EXC")) for r in last.values())
    flag = n > 50 and (ok == 0 or inf > n / 2)
    print(f"  health {run} cycle {c}: tried {n}, proved {ok}, infra {inf}" + ("   <-- BAD" if flag else ""), flush=True)
    bad |= flag
sys.exit(1 if bad else 0)
