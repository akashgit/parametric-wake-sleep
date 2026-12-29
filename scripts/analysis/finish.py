"""E7: the teacher finishes nearly-done ladders. For each arm, take the ladders where the arm's apprentice has proved all but 1..MAX
main steps (directly or via a proved sub-ladder). Opus proves the steps left (same procedure as E6: brief, 2 rounds with Lean
feedback, cached per step in RUN/opus_steps.jsonl and shared by all arms). Then each arm's ladder is assembled with its own step
proofs plus Opus's. Measures how much Opus work each arm needs per theorem: practice should shift work from the API to the weights.
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 OPUS_TAG=RUN_finish python finish.py RUN [--max-left 2] [--par 6] [--no-opus]
        -> RUN/opus_steps.jsonl (new steps, src=finish), RUN/finish_ARM.jsonl
    --upto R: snapshot after round R (arms' cycles up to R; system proofs with round <= R) -> RUN/finish_ARM_rR.jsonl
    python finish.py RUN --report"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run); MAX = B.arg("--max-left", 2)
tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
T2 = {}
if os.path.exists(f"{rd}/teach2.jsonl"):
    for s2 in map(json.loads, open(f"{rd}/teach2.jsonl")):
        if s2.get("ok"): T2[(s2["key"], s2["step"])] = s2
ARMS = ["app", "frozen", "retr"]
UPTO = B.arg("--upto", 99)          # snapshot after round UPTO: only the arms' cycles up to that round, and system proofs of rounds <= UPTO
T.ARM_CYCLES.update({"app": lambda c: c <= UPTO, "frozen": lambda c: c == 0 or 100 < c <= 100 + UPTO, "retr": lambda c: c == 0 or 200 < c <= 200 + UPTO or 250 < c <= 250 + UPTO})
TAG = f"_r{UPTO}" if UPTO < 99 else ""
OS = f"{rd}/opus_steps.jsonl"
def opus_cache():
    return {(x["key"], x["step"]): x for x in map(json.loads, open(OS)) if not str(x.get("why", "")).startswith("INFRA")} if os.path.exists(OS) else {}
def sysfile(a): return f"{rd}/system.jsonl" if a == "app" else f"{rd}/system_{a}.jsonl"
def own_proved(a):
    return {x["key"] for x in map(json.loads, open(sysfile(a))) if x["ok"] and x.get("round", 0) <= UPTO} if os.path.exists(sysfile(a)) else set()


def state(a):
    """(P, left): the arm's proofs (all_proofs) and, per ladder, the main steps it has not proved (directly or via a sub-ladder)."""
    P = T.solved_steps(rd, all_proofs=True, arm=a)
    def via_sub(k, nm):
        s2 = T2.get((k, nm)); sp = P.get(k + "##" + nm, {})
        return s2 if s2 and all(x in sp for x, _ in s2["steps"]) else None
    left = {k: [nm for nm, _ in r["steps"] if nm not in P.get(k, {}) and not via_sub(k, nm)] for k, r in L.items()}
    return P, left, via_sub


if "--report" in sys.argv:
    O = opus_cache(); cost = {}
    print(f"## {run}: teacher finishes ladders with 1..{MAX} steps left" + (f" (after round {UPTO})" if TAG else ""))
    print("| arm | proved by the apprentice alone | + finished by Opus | Opus step calls used | steps Opus was asked |")
    print("|---|---|---|---|---|")
    for a in ARMS:
        own = own_proved(a)
        f = f"{rd}/finish_{a}{TAG}.jsonl"; F = [json.loads(l) for l in open(f)] if os.path.exists(f) else []
        fin = {x["key"] for x in F if x["ok"]} - own
        P, left, _ = state(a)
        asked = {(k, nm) for k, u in left.items() if 1 <= len(u) <= MAX for nm in u}
        calls = sum(O[s].get("rounds") or 2 for s in asked if s in O)
        print(f"| {a} | {len(own)} | {len(fin)} | {calls} | {len(asked)} ({sum(O[s]['ok'] for s in asked if s in O)} proved) |")
    sys.exit()

lock = threading.Lock()
if "--no-opus" not in sys.argv:
    O = opus_cache(); need = set()
    for a in ARMS:
        P, left, _ = state(a)
        need |= {(k, nm) for k, u in left.items() if 1 <= len(u) <= MAX for nm in u}
    todo = sorted(need - set(O)); print(f"{run}: {len(need)} steps left in nearly-done ladders over all arms; {len(todo)} new for Opus", flush=True)
    def one(s):
        k, nm = s; r = L[k]; i = [n for n, _ in r["steps"]].index(nm); stmt = r["steps"][i][1]
        t = TK[k]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"])
        ctx = prefix + ("\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in r["steps"][:i]) if i else "")
        try: res = B.opus_task(dict(name=nm, stmt=stmt), ctx, lib, 2)
        except Exception as e: res = dict(ok=False, why=f"INFRA EXC {e}")
        rec = dict(key=k, step=nm, idx=i, ok=bool(res.get("ok")), rounds=res.get("rounds"), proof=res.get("proof"), why=str(res.get("why", ""))[:300], src="finish")
        with lock:
            with open(OS, "a") as f: f.write(json.dumps(rec) + "\n")
            print(nm, "OPUS OK" if rec["ok"] else "failed " + rec["why"][:100], flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, todo))

O = opus_cache()
for a in ARMS:
    P, left, via_sub = state(a); out = f"{rd}/finish_{a}{TAG}.jsonl"
    own = own_proved(a)
    done = {x["key"] for x in map(json.loads, open(out)) if not x.get("infra")} if os.path.exists(out) else set()
    ready = [k for k, u in left.items() if 1 <= len(u) <= MAX and k not in own and k not in done and all(O.get((k, nm), {}).get("ok") for nm in u)]
    print(f"{run} {a}: {len(ready)} ladders completable with Opus's step proofs", flush=True)
    def asm(k):
        r = L[k]; t = TK[k]; prefix, _ = T.context(t, tasks, order); steps, alts = [], {}
        for nm, st in r["steps"]:
            if nm in P.get(k, {}): steps.append((nm, st)); alts[nm] = P[k][nm][1]
            elif via_sub(k, nm):
                s2 = via_sub(k, nm); sp = P[k + "##" + nm]
                for x, xs in s2["steps"]: steps.append((x, xs)); alts[x] = sp[x][1]
                steps.append((nm, st)); alts[nm] = [s2["assembly"]]
            else: steps.append((nm, st)); alts[nm] = [O[(k, nm)]["proof"]]
        choice = {nm: 0 for nm, _ in steps}
        for attempt in range(7):
            proofs = {nm: alts[nm][choice[nm]] for nm, _ in steps}
            src, first = T.ladder_src(prefix, steps, t, r["assembly"], proofs)
            rc, o = B.lean(src)
            errs = T.errors_after(o, first); sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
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
        rec = dict(key=k, name=t["name"], arm=a, ok=ok, infra=infra, opus_steps=left[k], retries=attempt,
                   why="" if ok else (o[-300:] if not errs else errs[0][1][:300]), src=src[src.find(steps[0][1][:40]):] if ok else None)
        with lock:
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
            print(a, t["name"], "FINISHED" if ok else ("INFRA" if infra else "assembly failed"), flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(asm, ready))
