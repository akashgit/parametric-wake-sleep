"""Strict audit of whole-theorem ("system") proofs, independent of the pipeline's own checks.
For every proved record of system.jsonl / system_frozen.jsonl / system_retr.jsonl of RUN:
  1. the final theorem's header is the original statement, character for character;
  2. every other declaration in the proof is a ladder step (teach.jsonl) or sub-step (teach2.jsonl) with Opus's exact statement;
  3. no banned token (sorry, admit, axiom, native_decide, implemented_by, extern, skipKernelTC, decide +kernel, ofReduceBool);
  4. it compiles after the REAL file prefix (the development's own proofs, not the `sorry`-elided prefix the models saw), with a
     clean exit, no error and no `sorry` warning, and `#print axioms` lists only propext / Classical.choice / Quot.sound.
    LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python audit_system.py RUN [--par 8]        -> runs/bp/RUN/audit_system.jsonl (resumable)
    --opus-more: audit the E2 Opus-alone successes (RUN/opus_more.jsonl) instead, as arm "opus2" (only the theorem itself allowed)
    --beyond: audit the E8 controls (RUN/beyond_opus.jsonl): Opus-alone successes after more retries as arm "opus8" (only the
              theorem allowed), and Opus's own-ladder assemblies (Opus's step proofs from RUN/opus_steps.jsonl) as arm opusL.
    --p2: audit runs/bp/p2/assembled.jsonl successes of RUN (stuck ladders finished with P1-cracked steps) as arm p2."""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
BANNED = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|extern|skipKernelTC|decide\s*\+\s*kernel|ofReduceBool)\b")
STD = {"propext", "Classical.choice", "Quot.sound"}
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", s, flags=re.S)).strip()

rd = os.path.join(B.ROOT, "runs/bp", sys.argv[1]); tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
T2 = {}
if os.path.exists(f"{rd}/teach2.jsonl"):
    for s2 in map(json.loads, open(f"{rd}/teach2.jsonl")):
        if s2.get("ok"): T2.setdefault(s2["key"], {})[s2["step"]] = s2
out = f"{rd}/audit_system.jsonl"
done = {(a["arm"], a["key"]) for a in map(json.loads, open(out)) if not a.get("infra")} if os.path.exists(out) else set()
jobs = []
for arm, f in (("app", "system.jsonl"), ("frozen", "system_frozen.jsonl"), ("retr", "system_retr.jsonl")):
    if os.path.exists(f"{rd}/{f}"):
        jobs += [(arm, r) for r in map(json.loads, open(f"{rd}/{f}")) if r["ok"] and (arm, r["key"]) not in done]
if "--opus-more" in sys.argv:   # E2 (opus_alone_more.py): Opus-alone whole-theorem successes, audited the same way (no steps allowed)
    jobs = [("opus2", dict(r, src=TK[r["key"]]["stmt"] + " :=" + r["proof"])) for r in map(json.loads, open(f"{rd}/opus_more.jsonl"))
            if str(r.get("ok")) == "True" and ("opus2", r["key"]) not in done]
if "--beyond" in sys.argv:      # E8 (beyond_opus.py): both Opus-alone controls
    OPC = {(x["key"], x["step"]): x for x in map(json.loads, open(f"{rd}/opus_steps.jsonl")) if not str(x.get("why", "")).startswith("INFRA")}
    jobs = []
    for r in map(json.loads, open(f"{rd}/beyond_opus.jsonl")):
        if r.get("more_ok") and ("opus8", r["key"]) not in done:
            jobs.append(("opus8", dict(r, src=TK[r["key"]]["stmt"] + " :=" + r["more_proof"])))
        if r.get("ladder_ok") and ("opusL", r["key"]) not in done:
            st = L[r["key"]]["steps"]; pr = {nm: OPC[(r["key"], nm)]["proof"] for nm, _ in st}
            src, _ = T.ladder_src("", st, TK[r["key"]], L[r["key"]]["assembly"], pr)
            jobs.append(("opusL", dict(r, src=src.lstrip())))
if "--p2" in sys.argv:          # P2 (p2_assemble.py): stuck ladders completed with P1-cracked steps, audited as arm "p2"
    jobs = [("p2", r) for r in map(json.loads, open(os.path.join(B.ROOT, "runs/bp/p2/assembled.jsonl")))
            if r.get("ok") and r["run"] == sys.argv[1] and ("p2", r["key"]) not in done]
print(f"auditing {len(jobs)} whole-theorem proofs", flush=True); lock = threading.Lock(); tally = {}


def one(job):
    arm, r = job; t = TK[r["key"]]; src = r["src"]; why = []
    allowed = {short: norm(st) for short, st in ((nm, st) for nm, st in L[r["key"]]["steps"])} if arm not in ("opus2", "opus8") else {}
    for s2 in T2.get(r["key"], {}).values(): allowed.update({nm: norm(st) for nm, st in s2["steps"]})
    decls = [b for b in B.blocks(src) if B.split_decl(b)]
    extra = [b for b in B.blocks(src) if not B.split_decl(b) and B.S.strip_comments(b).strip()]
    if extra: why.append(f"non-declaration block {extra[0].strip()[:60]!r}")
    final = B.split_decl(decls[-1]) if decls else None
    if not final or norm(final[0] + final[1]) != norm(t["stmt"]): why.append("final statement differs from the original")
    for b in decls[:-1]:
        sd = B.split_decl(b); m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if not m or m.group(1) not in allowed: why.append(f"undeclared declaration {m.group(1) if m else sd[0][:60]!r}")
        elif norm(sd[0] + sd[1]) != allowed[m.group(1)]: why.append(f"step {m.group(1)} statement differs from the ladder")
    if BANNED.search(B.S.strip_comments(src)): why.append("banned token")
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read())
    real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real); real = real[:m.start()] if m else real
    head = real + "\n\n"; first = head.count("\n") + 1
    for attempt in range(3):
        rc, o = B.lean(head + src.rstrip() + f"\n\n#print axioms {re.sub(r'\.(\{.*)?$', '', t['name'])}\n")
        infra = o.startswith("error: ") or (rc != 0 and not re.search(r": error", o))
        if not infra: break
    errs = [e for l, e in ((int(x.group(1)), x.group(0)) for x in re.finditer(r":(\d+):\d+: error[^\n]*", o))]
    sor = [x for x in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(x.group(1)) >= first]
    ax = re.search(r"depends on axioms: \[([^\]]*)\]", o); axs = {a.strip() for a in ax.group(1).split(",")} if ax else set()
    if not infra:
        if rc != 0 or errs: why.append("compile: " + (errs[0][:200] if errs else f"exit {rc}"))
        if sor: why.append("uses sorry")
        if axs - STD: why.append(f"non-standard axioms {sorted(axs - STD)}")
        if not ax and "does not depend on any axioms" not in o: why.append("no #print axioms output")
    a = dict(arm=arm, key=r["key"], name=t["name"], ok=not infra and not why, infra=infra, axioms=sorted(axs), why=why or ([o[-200:]] if infra else []))
    with lock:
        with open(out, "a") as f: f.write(json.dumps(a) + "\n")
        c = "INFRA" if infra else ("ok" if a["ok"] else "FAIL"); tally[(arm, c)] = tally.get((arm, c), 0) + 1
        print(arm, t["name"], c, "; ".join(a["why"])[:200], flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, jobs))
print("AUDIT", sys.argv[1], dict(sorted(tally.items())), flush=True)
