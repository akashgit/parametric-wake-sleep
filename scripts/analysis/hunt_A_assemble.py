"""Track A step 5: try to assemble a survivor's whole theorem from its clean-round ladder, using for every step (and every sub-step of a
sub-ladder) a verified proof from ANY source (prover arms of the clean rounds, Opus step attempts, tonight's screens and Opus runs),
then strict-audit it (real file prefix, statement unchanged, `#print axioms`).
    python3 scripts/analysis/hunt_A_assemble.py RUN 'ROOTKEY' [--via-sub STEP ...]   -> runs/bp/hunt/A/assemble.jsonl
  --via-sub STEP: prove ladder step STEP through its teach2 sub-ladder (sub-steps + Opus's assembly) instead of a direct proof."""
import json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
STD = {"propext", "Classical.choice", "Quot.sound"}
BANNED = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|extern|skipKernelTC|decide\s*\+\s*kernel|ofReduceBool)\b")
run, root = sys.argv[1], sys.argv[2]; vs = sys.argv[sys.argv.index("--via-sub") + 1:] if "--via-sub" in sys.argv else []
rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}; t = TK[root]
L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}[root]
T2 = {s["step"]: s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok") and s["key"] == root}
P = {}                                                     # (key, step) -> [(source, proof)]
for l in open(f"{rd}/steps.jsonl"):
    x = json.loads(l)
    if x["ok"] and x["key"].split("##")[0] == root:
        for p in x.get("proofs") or [x["proof"]]: P.setdefault((x["key"], x["step"]), []).append((f"cycle{x['cycle']}", p))
for x in jl(f"{rd}/opus_steps.jsonl"):
    if x.get("ok") and x["key"] == root: P.setdefault((x["key"], x["step"]), []).append(("opus_" + str(x.get("src", "E6")), x["proof"]))
C = {c["id"]: c for c in jl(f"{A}/cands.jsonl")}
for f in os.listdir(A):                                    # tonight: screens (prover proofs) and Opus runs
    if f.startswith("screen_") or f.startswith("opus_"):
        for y in jl(f"{A}/{f}"):
            c = C.get(y["id"])
            if not c or c["root"] != root: continue
            for p in (y.get("proofs") or []) + ([y["proof"]] if y.get("ok") and y.get("proof") else []):
                P.setdefault((c["key"], c["step"]), []).append((f[:-6], p))
prefix, _ = T.context(t, tasks, order)
steps, proofs, how = [], {}, {}
for nm, st in L["steps"]:
    if nm in vs:
        s2 = T2[nm]
        for sn, ss in s2["steps"]:
            have = P.get((root + "##" + nm, sn))
            if not have: print("MISSING sub-step", sn); sys.exit(1)
            steps.append((sn, ss)); proofs[sn] = have[0][1]; how[sn] = have[0][0]
        steps.append((nm, st)); proofs[nm] = s2["assembly"]; how[nm] = "sub-ladder assembly (Opus)"
    else:
        have = P.get((root, nm))
        if not have: print("MISSING step", nm); sys.exit(1)
        steps.append((nm, st)); proofs[nm] = have[0][1]; how[nm] = have[0][0]
src, first = T.ladder_src(prefix, steps, t, L["assembly"], proofs)
body = src[len(prefix):]
Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read())
real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real); real = real[:m.start()] if m else real
nm_ = re.sub(r"\.(\{.*)?$", "", t["name"])
for label, head in (("elided", prefix), ("real", real)):
    rc, o = B.lean(head + body + f"\n\n#print axioms {nm_}\n")
    fl = (head + "\n\n").count("\n") + 1
    errs = [e for l_, e in ((int(x.group(1)), x.group(0)) for x in re.finditer(r":(\d+):\d+: error[^\n]*", o)) if l_ >= fl]
    sor = [x for x in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(x.group(1)) >= fl]
    ax = re.search(r"depends on axioms: \[([^\]]*)\]", o); axs = sorted({a.strip() for a in ax.group(1).split(",")}) if ax else []
    ok = not errs and not sor and ax is not None and set(axs) <= STD and not BANNED.search(B.S.strip_comments(body))
    rec = dict(run=run, root=root, prefix=label, ok=ok, errs=errs[:3], sorry=len(sor), axioms=axs, how=how, src=body)
    with open(f"{A}/assemble.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    print(label, "OK" if ok else "FAIL", errs[:2], len(sor), axs)
