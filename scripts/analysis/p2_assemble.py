"""P2: theorems beyond Opus's own ladder. For every stuck ladder (runs/bp/stuck_pool.jsonl: all unproved main steps are Opus-stuck)
whose stuck steps were ALL cracked in P1 (any of the given protocol TAGs), assemble the ladder with:
  apprentice proofs from the rounds (all arms; directly or via a proved teach2 sub-ladder), Opus's step proofs (opus_steps.jsonl),
  and the P1 proofs of the cracked stuck steps.
Compiled after the elided prefix the models saw (as the pipeline does), with up to 6 swaps to a step's next proof on errors.
Every success must then pass the strict audit (audit_system.py RUN --p2) and the Opus controls (p2_controls.py).
    LEAN_REMOTE=wsp5.minic BP_SLOTS=72 python p2_assemble.py TAG [TAG ...]     -> runs/bp/p2/assembled.jsonl (resumable)"""
import collections, json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
P2 = os.path.join(B.ROOT, "runs/bp/p2"); os.makedirs(P2, exist_ok=True); OUT = f"{P2}/assembled.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
tags = [a for a in sys.argv[1:] if not a.startswith("--")]
cracks = collections.defaultdict(list)                     # (key, step) -> [(tag, proof)]
for t in tags:
    for x in jl(f"{B.ROOT}/runs/bp/p1/{t}.jsonl"):
        if x.get("ok"):
            for p in x["proofs"]: cracks[(x["key"], x["step"])].append((t, p))
pool = jl(f"{B.ROOT}/runs/bp/stuck_pool.jsonl")
done = {x["key"] for x in jl(OUT) if not x.get("infra")}
ladders = {}
for x in pool:
    if x["stuck_ladder"] and all((x["key"], n) in cracks for n in x["left_union"]): ladders[x["key"]] = x
print(f"{len(ladders)} stuck ladders with every stuck step cracked (tags {tags}); {len(set(ladders) - done)} to assemble", flush=True)
for k, x in ladders.items():
    if k in done: continue
    run = x["run"]; rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}; r = L[k]; t = TK[k]
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    O = {}
    for o in jl(f"{rd}/opus_steps.jsonl"):
        if o.get("ok") and o.get("proof"): O.setdefault((o["key"], o["step"]), o["proof"])
    P = {}
    for a in ("app", "frozen", "retr"):
        for kk, d in T.solved_steps(rd, all_proofs=True, arm=a).items():
            for nm, (c, ps) in d.items(): P.setdefault(kk, {}).setdefault(nm, []).extend(p for p in ps if p not in P[kk].get(nm, []))
    steps, alts, how = [], {}, []
    for nm, st in r["steps"]:
        if (k, nm) in cracks and nm in x["left_union"]: steps.append((nm, st)); alts[nm] = [p for _, p in cracks[(k, nm)]]; how.append("P1")
        elif nm in P.get(k, {}): steps.append((nm, st)); alts[nm] = P[k][nm] + ([O[(k, nm)]] if (k, nm) in O else []); how.append("app")
        elif (k, nm) in O: steps.append((nm, st)); alts[nm] = [O[(k, nm)]]; how.append("opus")
        elif (k, nm) in T2 and all(s in P.get(k + "##" + nm, {}) for s, _ in T2[(k, nm)]["steps"]):
            s2 = T2[(k, nm)]
            for s, ss in s2["steps"]: steps.append((s, ss)); alts[s] = P[k + "##" + nm][s]
            steps.append((nm, st)); alts[nm] = [s2["assembly"]]; how.append("sub")
        else: steps = None; break
    if steps is None: print(k, "a step has no proof (pool out of date?)", flush=True); continue
    prefix, _ = T.context(t, tasks, order); choice = {nm: 0 for nm, _ in steps}
    for attempt in range(7):
        proofs = {nm: alts[nm][choice[nm]] for nm, _ in steps}
        src, first = T.ladder_src(prefix, steps, t, r["assembly"], proofs)
        rc, o = B.lean(src); errs = T.errors_after(o, first)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        ok = rc == 0 and not errs and not sor and not o.startswith("error:")
        if ok or not errs: break
        line, bad = first, None
        for nm, st in steps:
            n = (st + " :=" + proofs[nm].rstrip()).count("\n") + 1
            if line <= errs[0][0] < line + n: bad = nm; break
            line += n + 1
        if bad is None or choice[bad] + 1 >= len(alts[bad]): break
        choice[bad] += 1
    infra = not ok and not errs and (o.startswith("error:") or rc != 0)
    rec = dict(run=run, key=k, name=t["name"], ok=ok, infra=infra, how=how, stuck_steps=x["left_union"],
               by={nm: sorted({tg for tg, _ in cracks[(k, nm)]}) for nm in x["left_union"]}, retries=attempt,
               why="" if ok else (o[-300:] if not errs else errs[0][1][:300]), src=src[src.find(steps[0][1][:40]):] if ok else None)
    with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
    print(run, t["name"], "ASSEMBLED" if ok else ("INFRA" if infra else "assembly failed: " + rec["why"][:120]), how, flush=True)
