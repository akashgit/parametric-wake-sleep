import sys, json; sys.path.insert(0, '.')
import bpteach as T, bpwake as B
rd = B.ROOT + "/runs/bp/det1"
tasks, order, I, fb, key, targets = T.load(rd); TT = {key(t): t for t in tasks}
L = {r["key"]: r for r in map(json.loads, open(rd + "/teach.jsonl")) if r.get("ok")}
step = sys.argv[1]
r = next(x for x in map(json.loads, open(rd + "/steps.jsonl.preaudit")) if x["step"] == step and x["cycle"] == 0)
t = TT[r["key"]]; prefix, _ = T.context(t, tasks, order); before = L[r["key"]]["steps"][:r["idx"]]
ctx = prefix + ("\n\n" + "\n\n".join(x + " := by\n  sorry" for _, x in before) if before else "")
print(B.LEAN_DATA // 1000000, "GB", step, [(ok, w[:90]) for ok, w in B.check(dict(name=step, stmt=r["stmt"]), ctx, r["proofs"][:1])])
