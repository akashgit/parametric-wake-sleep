"""Practice progress of the current round: per run and arm, steps attempted / to do, proved, infra.
    python3 progress.py R   (reads runs/bp/clean/roundR_RUN.cyc)"""
import json, sys, collections, os
R = sys.argv[1]; BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp")
for run in ["det1", "det2", "der1", "con1"]:
    a = int(open(f"{BP}/clean/round{R}_{run}.cyc").read())
    last = {}
    for x in map(json.loads, open(f"{BP}/{run}/steps.jsonl")):
        last[(x["cycle"], x["key"], x["step"])] = x
    solved = collections.defaultdict(set)
    for (c, k, s), x in last.items():
        if x["ok"]: solved[c].add((k, s))
    out = []
    for name, c, prev in [("app", a, range(0, a)), ("frozen", 100 + a, [0] + list(range(101, 100 + a))), ("retr", 200 + a, [0] + list(range(201, 200 + a)))]:
        recs = [x for (cc, k, s), x in last.items() if cc == c]
        ok = sum(x["ok"] for x in recs); inf = sum((not x["ok"]) and x["why"].startswith(("INFRA", "EXC")) for x in recs)
        out.append(f"{name} {len(recs)} tried, {ok} ok, {inf} infra")
    print(run, "|", " | ".join(out))
