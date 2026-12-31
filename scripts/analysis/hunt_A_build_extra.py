"""Track A: candidate records for arbitrary clean-round ladder/sub-ladder steps (e.g. the other pieces needed to assemble a survivor's
theorem). python3 hunt_A_build_extra.py RUN 'KEY' STEP [STEP ...]   (KEY may be KEY##PARENTSTEP for sub-ladder steps)
-> appends src="extra" records (ids "extra|RUN|KEY|STEP") to runs/bp/hunt/A/cands.jsonl and prints the ids."""
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
run, k = sys.argv[1], sys.argv[2]; rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}; T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
have = {c["id"] for c in jl(f"{A}/cands.jsonl")}; root = k.split("##")[0]; t = TK[root]
prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[root]["top"])
if "##" in k:
    ps = k.split("##")[1]; s2 = T2[(root, ps)]; pr = L[root]; j = [n for n, _ in pr["steps"]].index(ps); steps = s2["steps"]; pre = pr["steps"][:j]
else: steps = L[root]["steps"]; pre = []
out = []
for nm in sys.argv[3:]:
    i = [n for n, _ in steps].index(nm); stmt = steps[i][1]; before = pre + steps[:i]
    ctx = prefix + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in before) if before else "")
    cid = f"extra|{run}|{k}|{nm}"; print(cid)
    if cid not in have: out.append(dict(id=cid, src="extra", run=run, key=k, root=root, step=nm, stmt=stmt, lib=lib, ctx=ctx, prompt=T.step_prompt(lib, ctx, nm, stmt), trained_proofs=[], main="##" not in k))
with open(f"{A}/cands.jsonl", "a") as f:
    for c in out: f.write(json.dumps(c) + "\n")
