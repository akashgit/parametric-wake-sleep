"""Track A widening 2 (large-sample trained screen on Opus-stuck steps): clean-round ladder steps that Opus failed with 2 attempts
(opus_steps.jsonl, ok false, not INFRA) and that NO prover ever proved (no passing record in steps.jsonl for any arm, none in the P1
128-try protocols). Same plain practice prompt for every arm. Pipeline: trained bpc3 256 fresh (stop at first confirmed pass) ->
untrained 256 fresh on the cracked ones -> Opus 8 attempts in a fresh conversation -> confirmations.
    python3 scripts/analysis/hunt_A_build_stuck.py   -> appends src="stuck" records to runs/bp/hunt/A/cands.jsonl; writes stuck_ids.txt
    (order: steps that are the ONLY unproved step of their ladder first, so a crack can complete a theorem)"""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
have = {c["id"] for c in jl(f"{A}/cands.jsonl")}; new = []
p1ok = {(x["run"], x["key"], x["step"]) for f in glob.glob(os.path.join(B.ROOT, "runs/bp/p1/*.jsonl")) for x in jl(f) if x.get("ok")}
for run in ["det1", "det2", "der1", "con1"]:
    rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    O = collections.defaultdict(list)
    for x in jl(f"{rd}/opus_steps.jsonl"):
        if not str(x.get("why", "")).startswith("INFRA"): O[(x["key"], x["step"])].append(x)
    proved = set(); tries = collections.Counter()
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if x["ok"]: proved.add((x["key"], x["step"]))
        if not str(x["why"]).startswith(("INFRA", "EXC")): tries[(x["key"], x["step"])] += x.get("n") or 0
    oproved = {k for k, v in O.items() if any(y["ok"] for y in v)}
    for (k, nm), v in O.items():
        if any(y["ok"] for y in v) or (k, nm) in proved or (run, k, nm) in p1ok or "##" in k or k not in L: continue
        t = TK[k]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"]); steps = L[k]["steps"]
        names = [n for n, _ in steps]
        if nm not in names: continue
        i = names.index(nm); stmt = steps[i][1]
        ctx = prefix + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in steps[:i]) if i else "")
        others = [n for n in names if n != nm and (k, n) not in proved and (k, n) not in oproved]
        cid = f"stuck|{run}|{k}|{nm}"
        if cid in have: continue
        new.append(dict(id=cid, src="stuck", run=run, key=k, root=k, step=nm, stmt=stmt, lib=lib, ctx=ctx, prompt=T.step_prompt(lib, ctx, nm, stmt),
                        opus_prior=[dict(ok=y["ok"], rounds=y.get("rounds"), src=y.get("src", "E6")) for y in v], prover_tries=tries[(k, nm)],
                        other_unproved=others, trained_proofs=[], main=True))
with open(f"{A}/cands.jsonl", "a") as f:
    for c in new: f.write(json.dumps(c) + "\n")
new.sort(key=lambda c: (len(c["other_unproved"]), c["prover_tries"]))
open(f"{A}/stuck_ids.txt", "w").write("\n".join(c["id"] for c in new) + "\n")
print("appended", len(new), "Opus-stuck never-proved steps;", collections.Counter(min(len(c["other_unproved"]), 3) for c in new), "(other unproved steps in the ladder)")
