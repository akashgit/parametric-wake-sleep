"""Teacher and apprentice (docs/self_extension/LEAP.md).

Opus (frozen) is the TEACHER: for a theorem it failed, it writes a ladder of small stepping-stone lemmas (statements only)
and the proof of the theorem from them. The small prover is the APPRENTICE: it practices on the steps (many samples each),
is LoRA-trained on its OWN verified step proofs (expert iteration, in its own style), and retries what it failed.
A theorem is solved by the system when every step has an apprentice proof and Opus's assembly compiles (whole file, Lean).

    python bpteach.py RUN teach [--par 12] [--limit K]          # Opus ladders -> teach.jsonl (<= 2 Opus calls per theorem)
    python bpteach.py RUN practice C --arm NAME [--n 16] [--par 12]   # apprentice tries every unsolved step -> steps.jsonl (cycle C)
    python bpteach.py RUN assemble                              # theorems whose steps are all proved -> system.jsonl (full Lean check)
    python bpteach.py RUN data C                                # sleep data: all verified apprentice step proofs -> teach_data_C.jsonl
    python bpteach.py RUN report
Targets: theorems of the test files (15-28) that Opus failed in its original 2 rounds (opus.jsonl), with the 12
whole-library BM25 statements of the best Opus-alone arm (idx_fresh_bm25.jsonl, field `top`).
"""
import concurrent.futures as cf, json, os, re, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpwake as B
S = B.S
IDX = "/tmp/pc/idx2"

TEACH_BRIEF = """You are the TEACHER in a two-member team proving theorems of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. Your partner is a small automated prover (a 7B model). It is fast and tireless and writes SHORT proofs well (a few tactics: `simp`, `rw`, `exact`, `apply`, `constructor`, `linarith`, `nlinarith`, `positivity`, `omega`, `field_simp`, `ring`, using a named lemma), but it cannot plan and it fails on anything longer than about 5 lines.

Your job for the theorem at the end of the file below: break it into small stepping-stone lemmas that your partner can prove, and prove the theorem from them. Output exactly one ```lean4 code block containing, in order:
1. Between 3 and 10 lemmas named `{short}_step1`, `{short}_step2`, ..., each followed by `:= by sorry`. Each must be TRUE, stated in full with every hypothesis it needs, and provable in at most ~5 short lines. A step may use earlier steps (by name). The steps are inserted right before the theorem, so the same `variable`s, `open`s and namespaces are in scope.
2. The theorem itself with its statement unchanged and a COMPLETE proof (no `sorry`) that uses the steps by name. Keep the hard reasoning in how you combine the steps; keep each step small.
Use only names that exist (the file, the listed statements, Mathlib). Do not restate the theorem itself as a step. No `sorry` except as the proofs of the steps; no `admit`, `native_decide` or new axioms."""

REPAIR = "\n\nYour ladder did not compile. Lean reported (line numbers refer to the steps followed by the theorem):\n{err}\nFix it. Same output format: the steps with `:= by sorry`, then the theorem with its complete proof."


def short(name): return name.split(".")[-1]


def load(rd):
    """meta.json (optional): {"region": ..., "files": [i, j] (targets only from files i..j-1 in import order), "lib": false}.
    det1 (no meta): New/Determinant, targets = Opus failures that have whole-library BM25 statements (idx_fresh_bm25.jsonl)."""
    M = json.load(open(f"{rd}/meta.json")) if os.path.exists(f"{rd}/meta.json") else {}
    tasks = json.load(open(f"{rd}/tasks.json")); order = [f for f in B.region_files(M.get("region", "New/Determinant")) if any(t["file"] == f for t in tasks)]
    I = json.load(open(f"{IDX}/index.json")) if M.get("lib", True) else {}
    op = {json.loads(l)["key"]: json.loads(l) for l in open(f"{rd}/opus.jsonl")}
    key = lambda t: t["file"] + "::" + t["name"]
    if M.get("lib", True): fb = {json.loads(l)["key"]: json.loads(l) for l in open(f"{rd}/idx_fresh_bm25.jsonl")}
    else: fb = {key(t): {"top": [], "ok": False} for t in tasks}          # no library statements in the teacher's prompt
    files = set(order[slice(*M["files"])]) if "files" in M else set(order)
    targets = [t for t in tasks if t["file"] in files and key(t) in fb and key(t) in op and not op[key(t)]["ok"] and not re.match(r"(EXC|INFRA)", op[key(t)]["why"])]
    return tasks, order, I, fb, key, targets


def libtext(I, top):
    return ("/-- Statements from other files of this development that may help (available by name):\n" + "\n\n".join(I[n]["stmt"] for n in top) + "\n-/\n\n") if top else ""


DOC_END = re.compile(r"\n*/--(?:(?!-/).)*-/\s*$", re.S)


def context(t, tasks, order):
    """B.context without a trailing doc comment of the target: it belongs to the theorem, and the ladder steps inserted before
    the theorem bring their own doc comments (two doc comments in a row are a parse error, which made every step of 6 ladders fail)."""
    prefix, x = B.context(t, tasks, order)
    m = DOC_END.search(prefix)
    return (prefix[:m.start()], x) if m else (prefix, x)


def parse_ladder(out, t):
    """-> (steps [(name, stmt)], assembly proof or None)."""
    cbs = re.findall(r"```lean4?\n(.*?)```", out or "", re.S)
    if not cbs: return [], None
    steps, asm = [], None
    for b in B.blocks(cbs[-1]):
        sd = B.split_decl(b)
        if not sd: continue
        m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if not m: continue
        nm = m.group(1)
        if short(nm) == short(t["name"]): asm = sd[2]          # first: a target that is itself a `_stepN` (teach2) is the theorem
        elif re.search(r"_step\d+$", nm): steps.append((nm, (sd[0] + sd[1]).rstrip()))
    return steps, asm


def ladder_src(prefix, steps, t, asm, proofs=None):
    """prefix + steps (proved by `proofs[name]` or sorry) + theorem with assembly. -> (src, first line of the ladder)."""
    head = prefix + "\n\n"; first = head.count("\n") + 1
    body = "\n\n".join(s + (" :=" + proofs[n].rstrip() if proofs and n in proofs else " := by\n  sorry") for n, s in steps)
    return head + body + "\n\n" + t["stmt"] + " :=" + asm.rstrip() + "\n", first


def errors_after(out, first):
    return [(int(m.group(1)), m.group(0)) for m in re.finditer(r":(\d+):\d+: error[^\n]*", out) if int(m.group(1)) >= first]


def validate(prefix, steps, t, asm):
    if not steps or asm is None: return False, "no steps or no theorem in the answer"
    if S.BANNED.search(S.strip_comments(asm)): return False, "banned keyword in the theorem's proof"
    src, first = ladder_src(prefix, steps, t, asm)
    rc, out = B.lean(src)
    if out == "error: timeout" or out.startswith("error: ssh"): return False, "INFRA " + out[:200]
    errs = errors_after(out, first)
    if rc != 0 and not errs and not errors_after(out, 0): return False, f"INFRA lean exited {rc} without errors (killed?)"
    if errs: return False, "; ".join(f"line {l - first + 1}: {e.split(': error', 1)[-1][:300]}" for l, e in errs[:6])
    thm = src[:src.rindex(t["stmt"])].count("\n") + 1           # the steps may use sorry; the theorem itself may not (`apply?`, `stop`, `hint` admit silently)
    if any(int(m.group(1)) >= thm for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out)):
        return False, f"line {thm - first + 1}: the theorem's proof is incomplete (a tactic such as `apply?` closed a goal with `sorry`); every goal must be closed"
    return True, ""


def teach(rd):
    tasks, order, I, fb, key, targets = load(rd)
    out = f"{rd}/" + B.arg("--teach-file", "teach.jsonl"); done = {json.loads(l)["key"] for l in open(out)} if os.path.exists(out) else set()
    if B.arg("--sample", 0):         # a fixed random subset of the targets (pilots, e.g. a cheaper Opus effort)
        import random; targets = random.Random(B.arg("--seed", 0)).sample(targets, B.arg("--sample", 0))
    todo = [t for t in targets if key(t) not in done][:B.arg("--limit", 10 ** 6)]
    print(f"{len(targets)} targets, {len(todo)} to teach", flush=True); lock = threading.Lock()

    def one(t):
        rec = dict(key=key(t), file=t["file"], name=t["name"], calls=0)
        try:
            prefix, _ = context(t, tasks, order); lib = libtext(I, fb[key(t)]["top"])
            code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
            prompt = TEACH_BRIEF.replace("{short}", short(t["name"])) + "\n\n```lean4\n" + code[-30000:] + "\n```"
            hist = ""
            for call in range(2):
                o = B.opus(prompt + hist); rec["calls"] += 1
                steps, asm = parse_ladder(o, t)
                ok, err = validate(prefix, steps, t, asm)
                rec.update(steps=steps, assembly=asm, ok=ok, why=err[:1500])
                if ok or err.startswith("INFRA"): break
                hist = REPAIR.format(err=err[:3000])
        except Exception as e:
            rec.update(ok=False, why=f"EXC {type(e).__name__}: {e}"[:300])
        with lock:
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
            print(t["name"], "ladder ok" if rec["ok"] else "ladder FAIL", len(rec.get("steps") or []), "steps", rec["calls"], "calls", rec["why"][:80], flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex: list(ex.map(one, todo))
    print("DONE", flush=True)


ARM_CYCLES = {"app": lambda c: c < 100, "frozen": lambda c: c == 0 or 100 <= c < 200, "retr": lambda c: c == 0 or 200 <= c < 300}


def solved_steps(rd, all_proofs=False, arm="app"):
    """(key -> step -> (first cycle, best proof)); with all_proofs, (cycle, [proofs best first]).
    arm: whose proofs count -- app (trained apprentice: cycles 0..99), frozen (cycle 0 + control cycles 100..199), retr (0 + 200..299)."""
    P, A = {}, {}; mine = ARM_CYCLES[arm]
    if os.path.exists(f"{rd}/steps.jsonl"):
        for r in map(json.loads, open(f"{rd}/steps.jsonl")):
            if r["ok"] and mine(r["cycle"]):
                P.setdefault(r["key"], {}).setdefault(r["step"], (r["cycle"], r["proof"]))
                A.setdefault(r["key"], {}).setdefault(r["step"], set()).update(r.get("proofs") or [r["proof"]])
    rank = lambda p: (bool(re.search(r"\b(exact|apply)\?", p)), S.size(p))
    for k in P:
        for nm in P[k]: P[k][nm] = (P[k][nm][0], sorted(A[k][nm], key=rank) if all_proofs else min(A[k][nm], key=rank))
    return P


def teach2(rd):
    """Adaptive teacher: for valid ladders with at most --max-left unsolved steps, Opus breaks each unsolved step into a
    sub-ladder (same brief, the step plays the theorem). Records keyed (key, step) -> teach2.jsonl."""
    tasks, order, I, fb, key, targets = load(rd); T = {key(t): t for t in tasks}
    L = [r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")]; ml = B.arg("--max-left", 2)
    out = f"{rd}/teach2.jsonl"; done, prev = set(), {}
    for x in (map(json.loads, open(out)) if os.path.exists(out) else []):      # an answer whose check died (INFRA) is re-checked, not re-bought
        if x.get("ok") or not x.get("why", "").startswith("INFRA"): done.add((x["key"], x["step"]))
        elif x.get("steps") and x.get("assembly"): prev[(x["key"], x["step"])] = x
    # --arms app,frozen,retr: a step is re-planned when it is stuck for ANY arm (ladder with 1..ml steps left for that arm), and every
    # arm practises every sub-ladder. Keyed on the trained arm alone, the teacher would aim only at its stuck points (unfair to controls).
    jobs, seen = [], set()
    for a in B.arg("--arms", "app").split(","):
        P = solved_steps(rd, arm=a)
        for r in L:
            left = [i for i, (nm, _) in enumerate(r["steps"]) if nm not in P.get(r["key"], {})]
            if 0 < len(left) <= ml:
                for i in left:
                    if (r["key"], r["steps"][i][0]) not in done and (r["key"], i) not in seen: seen.add((r["key"], i)); jobs.append((r, i))
    print(f"{len(jobs)} unsolved steps in ladders with <= {ml} left", flush=True); lock = threading.Lock()

    def one(job):
        r, i = job; t = T[r["key"]]; nm, stmt = r["steps"][i]; st = dict(name=nm, stmt=stmt)
        rec = dict(key=r["key"], step=nm, calls=0)
        try:
            prefix, _ = context(t, tasks, order); lib = libtext(I, fb[r["key"]]["top"])
            ctx = prefix + ("\n\n" + "\n\n".join(x + " := by\n  sorry" for _, x in r["steps"][:i]) if i else "")
            prompt = TEACH_BRIEF.replace("{short}", short(nm)) + "\n\n```lean4\n" + (lib + ctx + "\n\n" + stmt + " := by\n  sorry")[-30000:] + "\n```"
            hist = ""
            pv = prev.get((r["key"], nm))
            for call in range(2):
                if call == 0 and pv: steps, asm = pv["steps"], pv["assembly"]; rec["reused"] = True
                else: o = B.opus(prompt + hist); rec["calls"] += 1; steps, asm = parse_ladder(o, st)
                ok, err = validate(ctx, steps, st, asm)
                rec.update(steps=steps, assembly=asm, ok=ok, why=err[:1500])
                if ok or err.startswith("INFRA"): break
                hist = REPAIR.format(err=err[:3000])
        except Exception as e: rec.update(ok=False, why=f"EXC {type(e).__name__}: {e}"[:300])
        with lock:
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
            print(nm, "sub-ladder ok" if rec["ok"] else "sub-ladder FAIL", len(rec.get("steps") or []), rec["calls"], rec.get("why", "")[:80], flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex: list(ex.map(one, jobs))
    print("DONE", flush=True)


def step_prompt(lib, ctx, nm, stmt):
    return B.NOCOT.format(name=nm, code=(lib + ctx + "\n\n" + stmt + " := by\n  sorry")[-8000:])


def practice(rd, cycle):
    """The apprentice tries every step of every valid ladder that has no verified proof yet."""
    tasks, order, I, fb, key, targets = load(rd); T = {key(t): t for t in tasks}
    arm, n = B.arg("--arm", "frozen"), B.arg("--n", 16)
    if "@" in arm: a, port = arm.split("@"); B.ARMS[a] = dict(url=f"http://localhost:{port}/v1", model=a); arm = a
    L = [json.loads(l) for l in open(f"{rd}/" + B.arg("--teach-file", "teach.jsonl"))]; L = [r for r in L if r.get("ok")]
    sp = f"{rd}/" + B.arg("--steps-file", "steps.jsonl"); solved = set(); tried = set()
    sc = B.arg("--solved-cycles", "")      # e.g. "0": a step counts as solved only if solved in these cycles (controls see the same unsolved set)
    sc = {int(x) for x in sc.split(",") if x.strip()} if sc else None
    if os.path.exists(sp):
        for r in map(json.loads, open(sp)):
            if r["ok"] and (sc is None or r["cycle"] in sc): solved.add((r["key"], r["step"]))
            if r["cycle"] == cycle and not r["why"].startswith(("INFRA", "EXC")): tried.add((r["key"], r["step"]))   # infra failures get retried
    if os.path.exists(f"{rd}/teach2.jsonl") and "--no-sub" not in sys.argv:        # sub-ladders: a pseudo-ladder whose context includes the parent's earlier steps
        par = {r["key"]: r for r in L}
        for s2 in map(json.loads, open(f"{rd}/teach2.jsonl")):
            if not s2.get("ok") or s2["key"] not in par: continue
            pr = par[s2["key"]]; i = [nm for nm, _ in pr["steps"]].index(s2["step"])
            L.append(dict(key=s2["key"] + "##" + s2["step"], name=s2["step"], steps=s2["steps"], parent=s2["key"], pre_steps=pr["steps"][:i]))
    jobs = [(r, i) for r in L for i, (nm, _) in enumerate(r["steps"]) if (r["key"], nm) not in solved and (r["key"], nm) not in tried]
    if B.arg("--shard", ""):         # "i/n": this process takes every n-th step (several servers on one run and cycle, disjoint)
        import zlib; si, sn = map(int, B.arg("--shard", "").split("/"))     # by a stable hash of the step, not list position (processes start at different times)
        jobs = [(r, i) for r, i in jobs if zlib.crc32((r["key"] + "|" + r["steps"][i][0]).encode()) % sn == si]
    if B.arg("--steps-list", ""):    # only these (key, step) pairs, e.g. a redo of voided records
        keep = {(x["key"], x["step"]) for x in map(json.loads, open(B.arg("--steps-list", "")))}; jobs = [(r, i) for r, i in jobs if (r["key"], r["steps"][i][0]) in keep]
    if "--reverse" in sys.argv: jobs = jobs[::-1]    # a second worker on the same shard starts from the other end (tried_since_start dedupes)
    K = B.arg("--retrieve", 0)      # control "text instead of weights": the K most similar verified proofs (BM25 on statements) go in the prompt
    if K:
        sys.path.insert(0, "/tmp/pc/idx"); from common import SparseBM25
        EX = [json.loads(l)["response"] for l in open(B.arg("--retrieve-data", ""))]      # the very data the trained helper learned from
        BM = SparseBM25([e.split(":=")[0] for e in EX])
    print(f"cycle {cycle} arm {arm}: {len(L)} valid ladders, {len(jobs)} unsolved steps to try", flush=True); lock = threading.Lock()
    if jobs and not served(arm): print(f"ABORT: {arm} is not served at {B.ARMS[arm]['url']}", flush=True); sys.exit(2)
    dead = dict(run=0, stop=False); par = B.arg("--par", 12)      # fail fast: many empty replies in a row = the server died mid-run
    seen = dict(pos=os.path.getsize(sp) if os.path.exists(sp) else 0, t=time.time(), tried=set())
    def tried_since_start(k, nm):     # another process on the same run and cycle (a second pass, an early run) may have done it meanwhile
        with lock:
            if time.time() - seen["t"] > 30 and os.path.exists(sp):
                with open(sp) as f:
                    f.seek(seen["pos"]); chunk = f.read(); chunk = chunk[:chunk.rfind("\n") + 1]; seen["pos"] += len(chunk.encode())
                for l in chunk.splitlines():
                    try: x = json.loads(l)
                    except Exception: continue
                    if x["cycle"] == cycle and not x["why"].startswith(("INFRA", "EXC")): seen["tried"].add((x["key"], x["step"]))
                seen["t"] = time.time()
            return (k, nm) in seen["tried"]

    def one(job):
        if dead["stop"]: return
        r, i = job; root = r.get("parent", r["key"]); t = T[root]; nm, stmt = r["steps"][i]
        if tried_since_start(r["key"], nm): return
        try:
            prefix, _ = context(t, tasks, order); lib = libtext(I, fb[root]["top"])
            before = (r.get("pre_steps") or []) + r["steps"][:i]
            ctx = prefix + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in before) if before else "")
            prompt = step_prompt(lib, ctx, nm, stmt)
            if K:
                import numpy as np
                own = re.sub(r"\s+", " ", stmt.split(":=")[0]).strip()       # never retrieve a proof of this very statement (the round-2 leak:
                top = [EX[j] for j in np.argsort(-BM.scores(stmt), kind="stable")[:K + 8]     # the trained arm's proof of a step the retrieval
                       if own not in re.sub(r"\s+", " ", EX[j])][:K]                           # arm had not proved was handed to it)
                prompt = "Verified proofs of similar statements from this development (for reference):\n\n" + "\n\n".join(top) + "\n\n" + prompt
            outs = B.prover(arm, prompt, n)
            if not any((o or "").strip() for o in outs):     # dead server / missing tunnel: never a failure of the prover (round-1 bug)
                raise RuntimeError("INFRA: no prover output")
            proofs = [B.extract(o, nm) for o in outs]
            res = B.check(dict(name=nm, stmt=stmt), ctx, proofs)
            good = [proofs[j] for j, (ok, _) in enumerate(res) if ok]
            rec = dict(key=r["key"], step=nm, idx=i, cycle=cycle, arm=arm, ok=bool(good), npass=len(good), n=n,
                       proof=min(good, key=S.size) if good else None, proofs=sorted(set(p.strip() for p in good), key=S.size)[:8], why="" if good else (res[0][1] if res else "")[:200], prompt=prompt, stmt=stmt)
        except Exception as e:
            w = str(e) if str(e).startswith("INFRA") else f"EXC {e}"
            rec = dict(key=r["key"], step=nm, idx=i, cycle=cycle, arm=arm, ok=False, npass=0, n=n, proof=None, why=w[:200])
        with lock:
            with open(sp, "a") as f: f.write(json.dumps(rec) + "\n")
            print(cycle, r.get("name", ""), nm, "OK" if rec["ok"] else "-", rec["npass"], flush=True)
            dead["run"] = dead["run"] + 1 if rec["why"].startswith("INFRA: no prover output") else 0
            if dead["run"] >= max(8, 2 * par): dead["stop"] = True

    with cf.ThreadPoolExecutor(par) as ex: list(ex.map(one, jobs))
    if dead["stop"]: print(f"ABORT: {dead['run']} prover calls in a row returned nothing ({arm})", flush=True); sys.exit(3)
    print("DONE", flush=True)


def served(arm):
    """Is the arm's model listed by its server? (a missing tunnel or a dead server made round 1 of g1 record 0 proofs as failures)"""
    import urllib.request
    try: return any(m["id"] == B.ARMS[arm]["model"] for m in json.load(urllib.request.urlopen(B.ARMS[arm]["url"] + "/models", timeout=15))["data"])
    except Exception: return False


def assemble(rd):
    """Full Lean check of every ladder whose steps all have apprentice proofs (directly or via a proved sub-ladder).
    If the whole file fails inside a step, that step switches to its next verified proof (up to 6 retries)."""
    tasks, order, I, fb, key, targets = load(rd); T = {key(t): t for t in tasks}
    L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
    arm = B.arg("--arm", "app"); P = solved_steps(rd, all_proofs=True, arm=arm)
    T2 = {}
    if os.path.exists(f"{rd}/teach2.jsonl"):
        for s2 in map(json.loads, open(f"{rd}/teach2.jsonl")):
            if s2.get("ok"): T2[(s2["key"], s2["step"])] = s2
    def via_sub(k, nm):
        s2 = T2.get((k, nm)); sp = P.get(k + "##" + nm, {})
        return s2 if s2 and all(x in sp for x, _ in s2["steps"]) else None
    outp = f"{rd}/system.jsonl" if arm == "app" else f"{rd}/system_{arm}.jsonl"; done = {json.loads(l)["key"] for l in open(outp) if json.loads(l)["ok"]} if os.path.exists(outp) else set()
    ready = [k for k, r in L.items() if k not in done and all(nm in P.get(k, {}) or via_sub(k, nm) for nm, _ in r["steps"])]
    print(f"{len(ready)} ladders fully proved by the apprentice; checking", flush=True)
    for k in ready:
        r = L[k]; t = T[k]; prefix, _ = context(t, tasks, order)
        steps, alts, how = [], {}, []
        for nm, st in r["steps"]:
            if nm in P.get(k, {}): steps.append((nm, st)); alts[nm] = P[k][nm][1]; how.append("d")
            else:
                s2 = via_sub(k, nm); sp = P[k + "##" + nm]
                for x, xs in s2["steps"]: steps.append((x, xs)); alts[x] = sp[x][1]
                steps.append((nm, st)); alts[nm] = [s2["assembly"]]; how.append("s")
        choice = {nm: 0 for nm, _ in steps}; sig = "".join(how)
        rnd = max([P[k][nm][0] % 100 for nm, _ in r["steps"] if nm in P.get(k, {})] +              # round in which the last needed step was
                  [P[k + "##" + nm][x][0] % 100 for nm, _ in r["steps"] if nm not in P.get(k, {}) for x, _ in via_sub(k, nm)["steps"]] + [0])   # first solved (0 = cycle 0)
        for attempt in range(7):
            proofs = {nm: alts[nm][choice[nm]] for nm, _ in steps}
            src, first = ladder_src(prefix, steps, t, r["assembly"], proofs)
            rc, out = B.lean(src)
            errs = errors_after(out, first); sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out) if int(m.group(1)) >= first]
            ok = rc == 0 and not errs and not sor and not out.startswith("error: timeout")
            if ok or not errs: break
            line, bad = first, None                       # which step holds the first error?
            for nm, st in steps:
                n_lines = (st + " :=" + proofs[nm].rstrip()).count("\n") + 1
                if line <= errs[0][0] < line + n_lines: bad = nm; break
                line += n_lines + 1
            if bad is None or choice[bad] + 1 >= len(alts[bad]): break
            choice[bad] += 1
        rec = dict(key=k, name=t["name"], ok=ok, sig=sig, sub_steps=sig.count("s"), retries=attempt, round=rnd, arm=arm,
                   why="" if ok else (out[-300:] if not errs else errs[0][1][:300]), src=src[src.find(steps[0][1][:40]):] if ok else None)
        with open(outp, "a") as f: f.write(json.dumps(rec) + "\n")
        print(t["name"], "SYSTEM PROOF" if ok else "assembly failed", f"(retries {attempt})", flush=True)


def data(rd, cycle):
    seen, D = set(), []
    for r in map(json.loads, open(f"{rd}/steps.jsonl")):
        if not (r["ok"] and r.get("prompt")) or r["cycle"] > cycle: continue
        for p in r.get("proofs") or [r["proof"]]:          # every distinct verified proof of the step (its own style)
            if (r["key"], r["step"], p.strip()) in seen: continue
            seen.add((r["key"], r["step"], p.strip())); D.append(dict(prompt=r["prompt"], response=f"```lean4\n{r['stmt']} :={p.rstrip()}\n```"))
    p = f"{rd}/teach_data_{cycle}.jsonl"
    with open(p, "w") as f:
        for d in D: f.write(json.dumps(d) + "\n")
    print(p, len(D), "verified apprentice step proofs")


def report(rd):
    tasks, order, I, fb, key, targets = load(rd)
    L = [json.loads(l) for l in open(f"{rd}/teach.jsonl")] if os.path.exists(f"{rd}/teach.jsonl") else []
    ok = [r for r in L if r.get("ok")]
    print(f"targets {len(targets)}; taught {len(L)}; valid ladders {len(ok)} ({len(ok)/max(1,len(L)):.0%}); Opus calls {sum(r.get('calls', 0) for r in L)}; "
          f"steps per ladder {sum(len(r['steps']) for r in ok)/max(1,len(ok)):.1f}")
    if os.path.exists(f"{rd}/steps.jsonl"):
        St = [json.loads(l) for l in open(f"{rd}/steps.jsonl")]
        for c in sorted({r["cycle"] for r in St}):
            cs = [r for r in St if r["cycle"] == c]
            print(f"  cycle {c}: steps tried {len(cs)}, proved {sum(r['ok'] for r in cs)} ({sum(r['ok'] for r in cs)/max(1,len(cs)):.0%})")
        solved = {(r["key"], r["step"]) for r in St if r["ok"]}
        tot = sum(len(r["steps"]) for r in ok)
        full = sum(all((r["key"], nm) in solved for nm, _ in r["steps"]) for r in ok)
        print(f"  all cycles: steps proved {len(solved)}/{tot}; ladders with every step proved {full}/{len(ok)}")
    if os.path.exists(f"{rd}/system.jsonl"):
        Sy = [json.loads(l) for l in open(f"{rd}/system.jsonl")]
        good = {r["key"] for r in Sy if r["ok"]}
        fbok = {k for k, r in fb.items() if r["ok"]}
        print(f"  SYSTEM proofs (Opus failed 2 rounds): {len(good)}; of these, the library-wide one-call Opus arm also solved {len(good & fbok)}")


def audit(rd):
    """Re-check every step marked proved (cycles from --cycles, default all) and every system proof with the checker that
    requires a clean Lean exit (before the fix an OOM-killed check could count as a pass). Results -> audit.jsonl;
    --apply rewrites steps.jsonl / system.jsonl (backups *.preaudit) so that only audited proofs remain."""
    tasks, order, I, fb, key, targets = load(rd); T = {key(t): t for t in tasks}
    L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
    cyc = B.arg("--cycles", ""); cyc = {int(x) for x in cyc.split(",") if x.strip()} if cyc else None
    sp, ap = f"{rd}/" + B.arg("--steps-file", "steps.jsonl"), f"{rd}/" + B.arg("--audit-file", "audit.jsonl"); St = [json.loads(l) for l in open(sp)]
    syp = f"{rd}/" + B.arg("--system-file", "system.jsonl")
    done = {}
    if os.path.exists(ap):
        for a in map(json.loads, open(ap)):
            if not a.get("infra"): done[(a["key"], a["step"], a.get("cycle"))] = a
    jobs = [("step", i) for i, r in enumerate(St) if r["ok"] and (cyc is None or r["cycle"] in cyc) and (r["key"], r["step"], r["cycle"]) not in done]
    Sy = [json.loads(l) for l in open(syp)] if os.path.exists(syp) else []
    jobs += [("system", i) for i, r in enumerate(Sy) if r["ok"] and (r["key"], "SYSTEM", None) not in done]
    print(f"auditing {len(jobs)} records", flush=True); lock = threading.Lock(); tally = {}

    def one(job):
        kind, i = job
        if kind == "system":
            r = Sy[i]; t = T[r["key"]]; prefix, _ = context(t, tasks, order); first = (prefix + "\n\n").count("\n") + 1
            for attempt in range(3):
                rc, out = B.lean(prefix + "\n\n" + r["src"])        # the stored src starts at the first step (no imports)
                errs = errors_after(out, 0); sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out) if int(m.group(1)) >= first]
                infra = (rc != 0 and not errs) or out.startswith("error: ")
                if not infra: break
            a = dict(key=r["key"], step="SYSTEM", cycle=None, ok=not infra and rc == 0 and not errs and not sor, infra=infra, why=(errs[0][1] if errs else out[-200:] if infra else "")[:300])
        else:
            r = St[i]; root = r["key"].split("##")[0]; t = T[root]; prefix, _ = context(t, tasks, order)
            if "##" in r["key"]:
                s2 = next(x for x in map(json.loads, open(f"{rd}/teach2.jsonl")) if x.get("ok") and x["key"] + "##" + x["step"] == r["key"])
                pr = L[root]; j = [nm for nm, _ in pr["steps"]].index(s2["step"]); before = pr["steps"][:j] + s2["steps"][:r["idx"]]
            else: before = L[root]["steps"][:r["idx"]]
            ctx = prefix + ("\n\n" + "\n\n".join(x + " := by\n  sorry" for _, x in before) if before else "")
            ps = r.get("proofs") or ([r["proof"]] if r.get("proof") else [])
            for attempt in range(3):
                res = B.check(dict(name=r["step"], stmt=r["stmt"]), ctx, ps)
                infra = any(w.startswith("INFRA") or "killed?" in w for _, w in res)
                if not infra: break
            good = [p for p, (ok, _) in zip(ps, res) if ok]
            a = dict(key=r["key"], step=r["step"], cycle=r["cycle"], ok=bool(good), infra=infra and not good, good=good, why=[w[:200] for _, w in res])
        with lock:
            with open(ap, "a") as f: f.write(json.dumps(a) + "\n")
            c = "INFRA" if a["infra"] else ("ok" if a["ok"] else "FAIL"); tally[c] = tally.get(c, 0) + 1
            print(kind, a["cycle"], a["step"], c, (a["why"] if isinstance(a["why"], str) else "; ".join(a["why"]))[:120] if c != "ok" else "", flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 16)) as ex: list(ex.map(one, jobs))
    print("AUDIT", tally, flush=True)
    if "--apply" in sys.argv:
        A = {}
        for a in map(json.loads, open(ap)):
            if not a.get("infra"): A[(a["key"], a["step"], a.get("cycle"))] = a
        import shutil; shutil.copy(sp, sp + ".preaudit"); nfix = 0
        for r in St:
            a = A.get((r["key"], r["step"], r["cycle"]))
            if not r["ok"] or a is None or (cyc is not None and r["cycle"] not in cyc): continue
            if not a["ok"]: r.update(ok=False, npass=0, proof=None, proofs=[], why="AUDIT: " + "; ".join(a["why"])[:200]); nfix += 1
            else: r.update(proofs=a["good"], proof=min(a["good"], key=S.size), npass=len(a["good"]))
        with open(sp, "w") as f:
            for r in St: f.write(json.dumps(r) + "\n")
        if Sy:
            shutil.copy(syp, syp + ".preaudit")
            for r in Sy:
                a = A.get((r["key"], "SYSTEM", None))
                if r["ok"] and a is not None and not a["ok"]: r.update(ok=False, why="AUDIT: " + a["why"]); nfix += 1
            with open(syp, "w") as f:
                for r in Sy: f.write(json.dumps(r) + "\n")
        print(f"APPLIED: {nfix} records demoted", flush=True)


if __name__ == "__main__":
    rd = os.path.join(B.ROOT, "runs/bp", sys.argv[1]); cmd = sys.argv[2]
    if cmd == "teach": teach(rd)
    elif cmd == "practice": practice(rd, int(sys.argv[3]))
    elif cmd == "assemble": assemble(rd)
    elif cmd == "teach2": teach2(rd)
    elif cmd == "data": data(rd, int(sys.argv[3]))
    elif cmd == "report": report(rd)
    elif cmd == "audit": audit(rd)
