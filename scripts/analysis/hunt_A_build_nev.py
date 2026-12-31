"""Track A widening 3: clean-round ladder and sub-ladder steps that NO prover ever proved and that Opus was never given (no record in
opus_steps.jsonl). The trained arm tried most of them only 48 times (16 per round, bpc1/bpc2/bpc3), so items within bpc3's reach at a
few percent can still be there. Pipeline: trained bpc3 128 fresh (stop at first confirmed pass) -> untrained 256 fresh on the cracked
ones -> Opus 8 attempts -> confirmations. Plain practice prompt for every arm.
    python3 scripts/analysis/hunt_A_build_nev.py  -> appends src="nev" records to cands.jsonl; writes nev_ids.txt
    order: fewest other unproved main steps in the root ladder first (a crack there is closest to a whole theorem), sub-steps first."""
import collections, json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
have = {c["id"] for c in jl(f"{A}/cands.jsonl")}; new = []
for run in ["det1", "det2", "der1", "con1"]:
    rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok") and s["key"] in L}
    proved = set(); tries = collections.Counter()
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if x["ok"]: proved.add((x["key"], x["step"]))
        if not str(x["why"]).startswith(("INFRA", "EXC")) and x["cycle"] is not None and 1 <= x["cycle"] <= 99: tries[(x["key"], x["step"])] += x.get("n") or 0
    O = {(x["key"], x["step"]) for x in jl(f"{rd}/opus_steps.jsonl")}
    oproved = {(x["key"], x["step"]) for x in jl(f"{rd}/opus_steps.jsonl") if x.get("ok")}
    def sub_full(k, nm):
        s2 = T2.get((k, nm)); return bool(s2) and all((k + "##" + nm, sn) in proved for sn, _ in s2["steps"])
    miss = {k: [nm for nm, _ in r["steps"] if (k, nm) not in proved and (k, nm) not in oproved and not sub_full(k, nm)] for k, r in L.items()}
    items = [(k, None, nm) for k, r in L.items() for nm, _ in r["steps"]] + [(k, ps, nm) for (k, ps), s2 in T2.items() for nm, _ in s2["steps"]]
    for k, ps, nm in items:
        kk = k + "##" + ps if ps else k
        if (kk, nm) in proved or (kk, nm) in O: continue
        if ps is None and sub_full(k, nm): continue
        t = TK[k]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"])
        if ps: s2 = T2[(k, ps)]; pr = L[k]; j = [n for n, _ in pr["steps"]].index(ps); steps = s2["steps"]; pre = pr["steps"][:j]
        else: steps = L[k]["steps"]; pre = []
        i = [n for n, _ in steps].index(nm); stmt = steps[i][1]; before = pre + steps[:i]
        ctx = prefix + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in before) if before else "")
        cid = f"nev|{run}|{kk}|{nm}"
        if cid in have: continue
        others = [m for m in miss[k] if m != (ps or nm)]
        new.append(dict(id=cid, src="nev", run=run, key=kk, root=k, step=nm, stmt=stmt, lib=lib, ctx=ctx, prompt=T.step_prompt(lib, ctx, nm, stmt),
                        trained_tries=tries[(kk, nm)], other_missing=others, trained_proofs=[], main=ps is None))
with open(f"{A}/cands.jsonl", "a") as f:
    for c in new: f.write(json.dumps(c) + "\n")
new.sort(key=lambda c: (len(c["other_missing"]), c["main"], c["trained_tries"]))
open(f"{A}/nev_ids.txt", "w").write("\n".join(c["id"] for c in new) + "\n")
print("appended", len(new), "never-proved, never-Opus steps;", collections.Counter(min(len(c["other_missing"]), 3) for c in new), "main:", sum(c["main"] for c in new))
