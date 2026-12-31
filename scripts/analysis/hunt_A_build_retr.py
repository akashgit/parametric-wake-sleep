"""Track A widening: clean-round steps proved ONLY by the retrieval arm (untrained prover + 4 retrieved verified proofs in the prompt;
cycles 201-299), never by the trained or the untrained arm with the plain prompt. They enter the same screens with the PLAIN practice
prompt (bpteach.step_prompt, identical for the trained and the untrained arm): untrained 256 -> trained fresh screen -> Opus.
    python3 scripts/analysis/hunt_A_build_retr.py   -> appends src="retr" records to runs/bp/hunt/A/cands.jsonl (ids "retr|RUN|KEY|STEP")"""
import collections, json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
have = {c["id"] for c in jl(f"{A}/cands.jsonl")}; new = []
for run in ["det1", "det2", "der1", "con1"]:
    rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    arms = collections.defaultdict(set); rates = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); rproofs = {}
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if str(x["why"]).startswith(("INFRA", "EXC")): continue
        c = x["cycle"]; a = "trained" if c is not None and 1 <= c <= 99 else "frozen" if c is not None and 101 <= c <= 199 else "c0" if c == 0 else "retr" if c is not None and 201 <= c <= 299 else "other"
        k = (x["key"], x["step"]); rates[k][a][0] += x.get("npass") or 0; rates[k][a][1] += x.get("n") or 0
        if x["ok"]: arms[k].add(a); rproofs.setdefault(k, x.get("proofs") or [x["proof"]])
    for (k, nm), s in arms.items():
        if s != {"retr"}: continue
        root = k.split("##")[0]; t = TK[root]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[root]["top"])
        if "##" in k:
            pstep = k.split("##")[1]; s2 = T2[(root, pstep)]; pr = L[root]; j = [n for n, _ in pr["steps"]].index(pstep); steps = s2["steps"]; pre = pr["steps"][:j]
        else: steps = L[root]["steps"]; pre = []
        i = [n for n, _ in steps].index(nm); stmt = steps[i][1]; before = pre + steps[:i]
        ctx = prefix + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in before) if before else "")
        cid = f"retr|{run}|{k}|{nm}"
        if cid in have: continue
        new.append(dict(id=cid, src="retr", run=run, key=k, root=root, step=nm, stmt=stmt, lib=lib, ctx=ctx, prompt=T.step_prompt(lib, ctx, nm, stmt),
                        rates={a: v for a, v in rates[(k, nm)].items()}, retr_proofs=rproofs[(k, nm)][:4], trained_proofs=[], main="##" not in k))
with open(f"{A}/cands.jsonl", "a") as f:
    for c in new: f.write(json.dumps(c) + "\n")
print("appended", len(new), "retrieval-only candidates")
