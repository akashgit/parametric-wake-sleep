"""Apply the verdicts of audit_opus_ladders.py (bug 11: the checker accepted `sorry`; STATE.md §0).      python fix_ladders_opus.py RUN [--apply] [--repair]
  Opus baseline: a success that fails the fixed checker becomes a failure (opus.jsonl ok=False, why "AUDIT: ...", rounds kept).
      --repair: when the fake pass came in round 1 of 2, Opus gets the round it never had (same prompt, its previous answer and
      Lean's verdict, exactly as bpwake.opus_task would have continued). Theorems still failed become targets (bpteach.load).
  Ladders whose assembly fails re-validation are removed from teach.jsonl (with their teach2 and step records), so that
      `bpteach.py RUN teach` writes them again (<= 2 Opus calls, like every ladder). Failed sub-ladders are removed from teach2.jsonl.
Without --apply: report only. Backups: *.pre_fix11."""
import json, os, shutil, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run); apply = "--apply" in sys.argv
src = os.path.join(B.ROOT, "runs/bp", "det1" if run == "det2" else run)        # det2 reuses det1's Opus baseline (same opus.jsonl)
def verdicts(p):
    A = {}
    for a in (map(json.loads, open(p)) if os.path.exists(p) else []):
        if not a["infra"]: A[(a["key"], a.get("step"))] = a
    return A
AO, AL = verdicts(f"{src}/audit_opus.jsonl"), verdicts(f"{rd}/audit_ladders.jsonl")
O = [json.loads(l) for l in open(f"{rd}/opus.jsonl")]
unaudited = [r for r in O if r["ok"] and (r["key"], None) not in AO]
fake = {k for (k, _), a in AO.items() if not a["ok"]}
bad_lad = {k for (k, s), a in AL.items() if s is None and not a["ok"]}
bad_sub = {(k, s) for (k, s), a in AL.items() if s is not None and not a["ok"]}
print(f"{run}: opus successes {sum(r['ok'] for r in O)}, unaudited {len(unaudited)}, fake {len(fake & {r['key'] for r in O if r['ok']})}; "
      f"ladders failing re-validation {len(bad_lad)}, sub-ladders {len(bad_sub)}")
for k in sorted(fake): print("  fake Opus pass:", k, AO[(k, None)]["why"][:120])
for k in sorted(bad_lad): print("  bad ladder:", k, AL[(k, None)]["why"][:120])
for k, s in sorted(bad_sub): print("  bad sub-ladder:", k, s, AL[(k, s)]["why"][:120])
if unaudited: print(f"  WARNING: {len(unaudited)} Opus successes not audited yet (e.g. {unaudited[0]['name']})")
if not apply: sys.exit(0)

shutil.copy(f"{rd}/opus.jsonl", f"{rd}/opus.jsonl.pre_fix11")
def save():
    with open(f"{rd}/opus.jsonl", "w") as f:
        for r in O: f.write(json.dumps(r) + "\n")
for r in O:
    if r["ok"] and r["key"] in fake: r.update(ok=False, proof_fake=r.get("proof"), why="AUDIT: " + AO[(r["key"], None)]["why"][:300])
save()
tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}; tk = {key(t) for t in targets}
if "--repair" in sys.argv:          # only theorems that are targets of THIS run (det1 and det2 share one baseline: no double calls)
    for r in O:
        if r["key"] in fake and r["key"] in tk and r.get("proof_fake") is not None and r.get("rounds", 2) < 2:
            t = TK[r["key"]]; prefix, lib = B.context(t, tasks, order)
            code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"; prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
            hist = (f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(r['proof_fake'] or '').rstrip()}\n```\nLean reported:\n"
                    f"declaration uses `sorry`: a tactic such as `apply?` closed a goal without proving it. The proof must close every goal.\nFix it.")
            os.environ["OPUS_TAG"] = f"{run}_fix11_repair"; out = B.opus(prompt + hist); p = B.extract(out, t["name"])
            ok, err = B.check(t, prefix, [p])[0]
            r.update(ok=ok, proof=p if ok else None, rounds=2, why="" if ok else ("repair round: " + (err or "no proof"))[:300])
            print("  repair round:", t["name"], "SOLVED" if ok else "failed", flush=True); save()
if bad_lad or bad_sub:
    for fn in ("teach.jsonl", "teach2.jsonl", "steps.jsonl"):
        if os.path.exists(f"{rd}/{fn}"): shutil.copy(f"{rd}/{fn}", f"{rd}/{fn}.pre_fix11")
    L = [json.loads(l) for l in open(f"{rd}/teach.jsonl")]
    with open(f"{rd}/teach.jsonl", "w") as f:
        for r in L:
            if r["key"] not in bad_lad: f.write(json.dumps(r) + "\n")
    if os.path.exists(f"{rd}/teach2.jsonl"):
        L2 = [json.loads(l) for l in open(f"{rd}/teach2.jsonl")]
        with open(f"{rd}/teach2.jsonl", "w") as f:
            for r in L2:
                if r["key"] not in bad_lad and (r["key"], r["step"]) not in bad_sub: f.write(json.dumps(r) + "\n")
    if os.path.exists(f"{rd}/steps.jsonl"):
        St = [json.loads(l) for l in open(f"{rd}/steps.jsonl")]
        drop = lambda r: r["key"].split("##")[0] in bad_lad or any(r["key"] == k + "##" + s for k, s in bad_sub)
        with open(f"{rd}/steps.jsonl", "w") as f:
            for r in St:
                if not drop(r): f.write(json.dumps(r) + "\n")
print(f"{run}: applied", flush=True)
