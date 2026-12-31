"""Track A (HANDOFF §0.3), step 1: build the candidate list with each item's exact prover prompt and check context.
Two sources:
  clean : steps proved by the TRAINED arm (cycles 1-99) and never by the untrained arm (cycle 0, 101-199) in the clean rounds
          (runs/bp/hunt/pool_trained_only.json, 186). Prompt = the stored prompt of the trained arm's first passing record;
          check context = elided file prefix + earlier ladder steps (and parent steps for sub-steps) as `sorry`, exactly as in
          bpteach.practice. The rebuilt prompt is asserted equal to the stored one.
  v23   : pieces of the v2/v3 plan trees on the 38 (runs/bp/adapt3/main/res.jsonl) proved by a prover (P = bpc3 or S = specialist).
          Context = adaptive3.node_ctx with allowed = the pieces resolved before the round the piece was first proved (same rule
          as v3 practice; tree = the current tree.json). Prompt = bpteach.step_prompt(lib, ctx, item, stmt).
    python3 scripts/analysis/hunt_A_build.py   -> runs/bp/hunt/A/cands.jsonl
"""
import collections, json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
OUT = os.path.join(B.ROOT, "runs/bp/hunt/A"); os.makedirs(OUT, exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
cands = []

# ---------------- clean rounds
pool = json.load(open(os.path.join(B.ROOT, "runs/bp/hunt/pool_trained_only.json")))
byrun = collections.defaultdict(list)
for o in pool: byrun[o["run"]].append(o)
nbad = 0
for run, items in byrun.items():
    rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    want = {(o["key"], o["step"]): o for o in items}; recs = collections.defaultdict(list)
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if (x["key"], x["step"]) in want and x["cycle"] is not None and 1 <= x["cycle"] <= 99 and not str(x["why"]).startswith(("INFRA", "EXC")):
            recs[(x["key"], x["step"])].append(x)
    for (k, nm), o in want.items():
        rs = sorted(recs[(k, nm)], key=lambda x: x["cycle"]); first = next(x for x in rs if x["ok"])
        root = k.split("##")[0]; t = TK[root]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[root]["top"])
        if "##" in k:
            pstep = k.split("##")[1]; s2 = T2[(root, pstep)]; pr = L[root]; j = [n for n, _ in pr["steps"]].index(pstep)
            steps = s2["steps"]; pre = pr["steps"][:j]
        else: steps = L[root]["steps"]; pre = []
        i = [n for n, _ in steps].index(nm); stmt = steps[i][1]
        before = pre + steps[:i]
        ctx = prefix + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in before) if before else "")
        prompt = T.step_prompt(lib, ctx, nm, stmt)
        same = prompt == first.get("prompt")
        if not same: nbad += 1
        cands.append(dict(id=f"{run}|{k}|{nm}", src="clean", run=run, key=k, root=root, step=nm, stmt=stmt, lib=lib, ctx=ctx,
                          prompt=first.get("prompt") or prompt, prompt_rebuilt_same=same, first_cycle=first["cycle"],
                          trained_cycles={str(x["cycle"]): [x["npass"], x["n"]] for x in rs},
                          trained_proofs=first.get("proofs") or [first["proof"]], rates=o["rates"], opus_prior=o["opus"], main=o["main"]))
print(f"clean: {sum(c['src'] == 'clean' for c in cands)} candidates; stored prompt != rebuilt for {nbad}", flush=True)

# ---------------- v2/v3 pieces
sys.argv = ["adaptive3.py", "main", "lib"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adaptive3 as A3
tr = A3.tree(); TG = {x["tid"]: x for x in A3.targets()}
R_ = jl(os.path.join(A3.D, "res.jsonl"))
agg = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); firstR = {}; proofs = collections.defaultdict(list); models = collections.defaultdict(set)
for r in R_:
    if r["arm"] not in ("P", "S"): continue
    k = (r["tid"], r["item"]); a = agg[k][r["arm"]]; a[0] += r["npass"]; a[1] += r["n"]
    if r["npass"] > 0:
        firstR[k] = min(firstR.get(k, 99), r["round"]); models[k].add(r.get("model", r["arm"]))
        for p in r.get("proofs", []):
            if p not in proofs[k]: proofs[k].append(p)
done_rs = {}
for (tid, item), R0 in sorted(firstR.items()):
    x = TG[tid]
    if (tid, R0) not in done_rs: done_rs[(tid, R0)] = set(A3.resolve(x, tr, A3.prover_proofs(("P", "S"), R0 - 1)))
    st = A3.stmt_of(x, tr, item); lib, ctx = A3.node_ctx(x, tr, item, done_rs[(tid, R0)])
    cands.append(dict(id=f"v23|{tid}|{item}", src="v23", run=x["run"], key=x["key"], root=x["key"], tid=tid, step=item, stmt=st, lib=lib, ctx=ctx,
                      prompt=T.step_prompt(lib, ctx, item, st), first_round=R0, rates={a: v for a, v in agg[(tid, item)].items()},
                      trained_proofs=proofs[(tid, item)][:8], models=sorted(models[(tid, item)])))
print(f"v23: {sum(c['src'] == 'v23' for c in cands)} candidates", flush=True)
with open(f"{OUT}/cands.jsonl", "w") as f:
    for c in cands: f.write(json.dumps(c) + "\n")
print("wrote", f"{OUT}/cands.jsonl", len(cands))
