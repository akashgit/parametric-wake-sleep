"""Track A queue helper: ids for the next stage. python3 hunt_A_queue.py retr_opus -> retrieval-only items with base 0/256 (base256r) and a
trained pass (tr3r), minus items whose exact statement+context Opus already proved elsewhere (known_opus below)."""
import json, os, sys
A = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
KNOWN = {"retr|det1|New/Determinant/Chain/TriangleLifts.lean::Exchange.modTransposedLift_eq_sum|modTransposedLift_eq_sum_step3":
         "v3 bar-B check (t11): Opus proved this ladder step, same context, in 1 attempt"}
if sys.argv[1] == "retr_opus":
    b = {y["id"] for y in jl(f"{A}/screen_base256r.jsonl") if not y.get("infra") and y["npass"] == 0 and y["n_checked"] == y["n_unique"]}
    t = {y["id"] for y in jl(f"{A}/screen_tr3r.jsonl") if not y.get("infra") and y["npass"] > 0}
    ids = sorted(i for i in b & t if not any(i.endswith(k.split("|", 1)[1]) or i == k for k in KNOWN))
    skipped = sorted(i for i in b & t if i not in ids)
    open(f"{A}/retr_opus_ids.txt", "w").write("\n".join(ids) + "\n")
    print(len(ids), "to Opus;", "skipped (known Opus-solvable):", skipped)
