"""Paired obligation-redesign test (approved 2 Jan 2027 by the user via the independent review; tag rt_redesign, Opus cap $35 on the
true tag total). One single-gap loop root at a time: the same form-B context (full library-wide list, full file list, the TRUE file
prefix, exactly the board pieces the checker allows marked PROVED/NOT PROVED, the gap lemma and its progress report) plus identically
retrieved source declarations of the gap statement's non-Mathlib constants; only the instruction line differs between the arms:
  D  "Prove the target lemma. Return the lemma with its complete proof in one Lean block."
  G  "First state and prove a general, reusable helper lemma under a new name from which the target follows, then prove the target by
      applying the helper by name. Return both in one Lean block."
G's connector (Lean only, part of G, logged separately): if a helper checks but the returned target proof fails, the target is also
tried as `first | exact H | (apply H <;> (first | rfl | assumption))` over the checked helpers.
PRIMARY = whole root solved: the answer (helpers + gap proof on the board's unchanged statement) compiled inside the assembled root file
(true prefix, the board's rule-verified pieces, the answer, the pieces the gap unlocks, the unchanged theorem with its plan's assembly),
verified facts only, search tactics in the answer substituted then re-checked, standard axioms, strict audit, kernel re-check.
All Lean checks use the grh project's own lakefile options (POPT below; plain options fail t26/t30's prefix, ledger #55).
Modes (files under runs/bp/redesign/):
  freeze    roots.json, split.json (compared with the review's expected.json: any difference stops), defs/ (one Lean probe per root),
            prompts/, spec.json                                     [Lean only]
  control   the zero-cost positive control: the review's known-good t6 route-9 solution through the scorer; must score solved
  run PHASE pilot | dev1 | conf1 | dev2 | conf2 | calexp   (the frozen call order); calls via fps.ocall under OPUS_TAG=rt_redesign
  report    summary.txt (per root and arm; exact McNemar G vs D on the CONFIRMATION novel roots)
    LEAN_REMOTE=rhbuild.minic BP_SLOTS=24 python3 scripts/analysis/redesign.py MODE"""
import collections, concurrent.futures as cf, hashlib, json, math, os, re, sys, threading, time
os.environ.setdefault("LEAN_REMOTE", "rhbuild.minic"); os.environ.setdefault("BP_SLOTS", "24")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../proofcomp/rh")); sys.path.insert(0, HERE)
_a = sys.argv; sys.argv = ["fps.py", "e1", "A"]; import fps as F; sys.argv = _a
B, T = F.B, F.T
OUT = os.path.join(B.ROOT, "runs/bp/redesign"); os.makedirs(OUT, exist_ok=True)
REV = os.path.expanduser("~/frontier-math/independent-review")
ORIG59 = os.path.join(REV, "transition-pilot/coordination/original59.json")
EXPECTED = os.path.join(REV, "redesign/expected.json")
ITEMS = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}
ROOTS = [0, 1, 2, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 17, 18, 21, 22, 24, 26, 29, 30, 31, 36, 37, 39, 41, 42, 43, 47]
CAL, EXPL = {6}, {11, 31, 47}
TAG, CAP = "rt_redesign", 35.0
POPT = "-DautoImplicit=false -DrelaxedAutoImplicit=false -DmaxSynthPendingDepth=3 -Dpp.unicode.fun=true -DmaxHeartbeats=4000000 --tstack=400000"
STD = {"propext", "Classical.choice", "Quot.sound"}; DEFCAP = 8000
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
lock = threading.Lock()
def W(name, rec):
    with lock, open(os.path.join(OUT, name), "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- boards (the re-checked loop boards; rule #50 caches, as in pack01)
RULE_CHECKS = jl(os.path.join(B.ROOT, "runs/bp/search_rule_checks.jsonl"))
RULE_SUBST = jl(os.path.join(B.ROOT, "runs/bp/search_rule_subst_cache.jsonl"))
RULE_LEDGER = {(x["family"], x["tid"]): x for x in jl(os.path.join(B.ROOT, "runs/bp/search_rule_subst.jsonl"))}
O59 = {x["tid"]: x for x in json.load(open(ORIG59)) if x["family"] == "loop"}
_BOARDS = {}


def board(tid):
    """(th, rs, opts): the loop board with rule-verified pieces rs (exact?/apply? proofs count only substituted or re-checked) and every
    resolvable option per piece (for the pieces the gap unlocks)."""
    if tid in _BOARDS: return _BOARDS[tid]
    with lock:          # F.D is global (fps.charge writes F.D/use.jsonl): set only while the Theorem is built, then restored
        d0 = F.D; F.D = os.path.join(B.ROOT, "runs/bp/fps/A")
        try: th = F.Theorem("loop", ITEMS[tid])
        finally: F.D = d0
    th.srch.update({x["key"]: x["ok"] for x in RULE_CHECKS if (x["family"], x["tid"]) == ("loop", tid)})
    th.subst.update({x["key"]: x["proof"] for x in RULE_SUBST if (x["family"], x["tid"]) == ("loop", tid)})
    opts = collections.defaultdict(list); orig = th._option
    def opt(n, *a):
        z = orig(n, *a)
        if z: opts[n].append(z)
        return z
    th._option = opt; rs = th.resolve(); th._option = orig
    e = RULE_LEDGER["loop", tid]
    assert len(rs) - int(F.THM in rs) == e["verified_new"] and (F.THM in rs) == e["resolves_new"], (tid, len(rs))
    assert hashlib.sha256(open(th.f, "rb").read()).hexdigest() == O59[tid]["tree_sha256"], tid
    _BOARDS[tid] = (th, rs, opts); return _BOARDS[tid]


def true_prefix(tid):
    tk = F.tinfo(ITEMS[tid])[2]; orig = open(os.path.join(B.GRH_LOCAL, tk["file"])).read()
    assert orig.count(tk["stmt"]) == 1
    head = orig.split(tk["stmt"])[0].rstrip() + "\n\n"; return head, tk


def extend(th, rs, opts, seed, extra=()):
    """rs plus the pieces that become provable (by search-free options) once the gap `seed` (and the NOT PROVED pieces the answer itself
    proves, `extra`) are granted."""
    r = dict(rs); r[seed] = ("hyp", None, []); old = -1
    for n in extra: r[n] = ("answer", None, [])
    while old != len(r):
        old = len(r)
        for n in th.all_nodes():
            if n in r: continue
            for z in opts[n]:
                if not F.SEARCH_TAC.search(B.S.strip_comments(z[1] or "")) and all(d in r for d in z[2]): r[n] = z; break
    return r


def avail(th, n):
    """the board pieces the checker puts before n (fps.Theorem.ctx; e2.avail)."""
    nd = th.tt["nodes"][n]; p = th.P(nd["plan"]); g = nd["step"]; lst = th.tt["order"].get(g, [])
    pre = lst if n == g else lst[:lst.index(n)]; facts = p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": facts = [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]] + facts
    return facts + pre


# ---------------------------------------------------------------- Lean (project options; messages with positions)
MSG = re.compile(r"^\S*?:(\d+):(\d+): (error|warning|info)[^:\n]*: ", re.M)


def lean(src, kernel=False):
    """-> (rc, output). kernel=True: compile to an .olean and replay it through leanchecker (fresh process)."""
    with B.slot() as i:
        for attempt in range(6):
            t0 = time.time()
            if kernel:
                mod = "RD" + hashlib.md5(src.encode()).hexdigest()[:10]; KC = "/tmp/redesign_kc"
                cmd = (f"cd {B.S.RBASE}/grh && mkdir -p {KC} && f={KC}/{mod}.lean && cat > $f && timeout -s KILL 1500 lake env lean {POPT} "
                       f"--root={KC} -M {B.LEAN_MEM} -j {B.LEAN_J} -o {KC}/{mod}.olean $f > {KC}/{mod}.log 2>&1; rc=$?; "
                       f"if [ $rc -ne 0 ]; then echo COMPILE_FAIL $rc; tail -5 {KC}/{mod}.log; rm -f {KC}/{mod}.*; exit 0; fi; "
                       f"timeout -s KILL 2400 lake env bash -c 'LEAN_PATH=$LEAN_PATH:{KC} leanchecker {mod}' 2>&1 | tail -5; "
                       f"echo KC_RC ${{PIPESTATUS[0]}}; rm -f {KC}/{mod}.*")
                tmo = 4000
            else:
                cmd = (f"cd {B.S.RBASE}/grh && f=$(mktemp /tmp/bpXXXXXX.lean) && cat > $f && timeout -s KILL 1180 lake env lean {POPT} "
                       f"-M {B.LEAN_MEM} -j {B.LEAN_J} $f; rc=$?; [ -f $f.memkill ] && echo \"excessive memory (watchdog killed this check)\"; "
                       f"rm -f $f $f.memkill; exit $rc"); tmo = 1200
            try:
                r = B._remote(i, cmd, tmo, src.encode()); out = (r.stdout + r.stderr).decode(errors="replace"); rc = r.returncode
                if rc == 255 and attempt < 5 and not re.search(r":\d+:\d+: (error|warning)|KC_RC|COMPILE_FAIL", out): time.sleep(20 * (attempt + 1)); continue
                if not kernel and rc == 137 and time.time() - t0 > 1150: out += "\nexcessive time (remote timeout, 1180 s)"
                if rc == 0 and B.CRASH.search(out): rc = 99
                return rc, out
            except B.subprocess.TimeoutExpired: return 1, "error: timeout"
            except Exception as e: err = str(e); time.sleep(10)
        return 1, f"error: ssh {err}"


def messages(out):
    ms = list(MSG.finditer(out))
    return [(int(m.group(1)), int(m.group(2)), m.group(3), out[m.end():(ms[i + 1].start() if i + 1 < len(ms) else len(out))]) for i, m in enumerate(ms)]


def killed(rc, out):
    return out in ("error: timeout",) or out.startswith("error: ssh") or "excessive time" in out or rc == 137 or \
        bool(re.search(r"memory_exception|excessive memory|out of memory", out))


# ---------------------------------------------------------------- roots, gaps, split
def choose_roots():
    ids = sorted(t for t, x in O59.items() if x["gaps"]); assert ids == ROOTS, ids
    rows = []
    for t in ROOTS:
        cands = sorted(({"seed": g["seed"], "routes": g["routes"], "direct": g["direct"], "hash": sha(f"{t}:{g['seed']}")} for g in O59[t]["gaps"]), key=lambda c: c["hash"])
        g = next(g for g in O59[t]["gaps"] if g["seed"] == cands[0]["seed"])
        rows.append(dict(tid=t, role="calibration" if t in CAL else "exploratory" if t in EXPL else "novel", gap=g["seed"], routes=g["routes"],
                         direct=g["direct"], stmt=g["stmt"], available=g["available"], chosen_hash=cands[0]["hash"], candidates=cands,
                         tree_sha256=O59[t]["tree_sha256"]))
    return rows


def split(rows):
    files = collections.defaultdict(list)
    for r in rows: files[F.tinfo(ITEMS[r["tid"]])[2]["file"]].append(r["tid"])
    groups = []; ndev = 0
    for f in sorted(files, key=sha):
        ts = sorted(files[f]); nov = [t for t in ts if t not in CAL | EXPL]
        stage = "dev" if ndev < 8 else "confirmation"
        if stage == "dev": ndev += len(nov)
        earlier = {}
        for t in ts:
            head, tk = true_prefix(t)
            earlier[t] = [q for q in ts if q != t and true_prefix(q)[1]["stmt"] in head]
        groups.append(dict(file=f, file_sha256=sha(f), stage=stage, roots=ts, novel=nov, mixed=bool(nov) and len(nov) < len(ts), earlier=earlier))
    role = {r["tid"]: r["role"] for r in rows}
    per = {t: dict(stage=g["stage"] if role[t] == "novel" else role[t], group_stage=g["stage"], file=g["file"], earlier=g["earlier"][t])
           for g in groups for t in g["roots"]}
    return dict(groups=groups, roots=per, dev=[t for g in groups if g["stage"] == "dev" for t in g["novel"]],
                confirmation=[t for g in groups if g["stage"] == "confirmation" for t in g["novel"]])


def compare_expected(rows, sp):
    """the review's independent reproduction; any difference stops the test before any call."""
    E = {x["tid"]: x for x in json.load(open(EXPECTED))}; diffs = []
    if set(E) != set(ROOTS): diffs.append(f"root sets differ: {sorted(set(E) ^ set(ROOTS))}")
    for r in rows:
        e = E.get(r["tid"]); t = r["tid"]
        if not e: continue
        mine = sp["roots"][t]
        for k, a, b in [("gap", r["gap"], e["gap"]), ("routes", r["routes"], e["routes"]), ("stage", mine["stage"], e["stage"]),
                        ("group", mine["group_stage"], e["group"]), ("earlier", sorted(mine["earlier"]), sorted(e["earlier"])),
                        ("source", mine["file"], e["source"]), ("stmt", r["stmt"], e["stmt"]), ("chosen_hash", r["chosen_hash"], e["chosen_hash"]),
                        ("n_helpers", len(r["available"]), e["n_helpers"])]:
            if a != b: diffs.append(f"t{t} {k}: mine {a!r} vs expected {b!r}")
    return diffs


# ---------------------------------------------------------------- retrieved definitions (one Lean probe per root)
PROBE = r"""

open Lean Elab Command Meta in
#eval show CommandElabM Unit from do
  let env ← getEnv
  let n ← liftTermElabM <| realizeGlobalConstNoOverloadWithInfo (mkIdent `@@GAP@@)
  let some ci := env.find? n | throwError "DEFREF_MISSING"
  let tys ← liftTermElabM <| forallTelescope ci.type fun xs g => do
    let mut ts : Array Expr := #[]
    for x in xs do ts := ts.push (← instantiateMVars (← inferType x))
    return ts.push (← instantiateMVars g)
  let canon : Name → Name := fun c0 => Id.run do
    let mut c := c0
    if let some info := env.getProjectionFnInfo? c then c := info.ctorName.getPrefix
    if let some (.ctorInfo v) := env.find? c then c := v.induct
    if isAuxRecursor env c || isNoConfusion env c then c := c.getPrefix
    if let some (.recInfo _) := env.find? c then c := c.getPrefix
    while c.isInternalDetail && !c.getPrefix.isAnonymous do c := c.getPrefix
    return c
  let mut order : Array Name := #[]
  for t in tys do
    if let some h := t.consumeMData.getAppFn.constName? then order := order.push h
  for t in tys do
    order := order ++ t.getUsedConstants
  let mut seen : NameSet := {}
  for c0 in order do
    let c := canon c0
    if seen.contains c then continue
    seen := seen.insert c
    match env.getModuleIdxFor? c with
    | none => if (env.find? c).isSome then IO.println s!"DEFREF_LOCAL {c}"
    | some idx =>
      let m := env.header.moduleNames[idx.toNat]!
      if m.getRoot == `Lib || m.getRoot == `New then
        match ← findDeclarationRanges? c with
        | some r => IO.println s!"DEFREF {c} {m} {r.range.pos.line} {r.range.endPos.line}"
        | none => IO.println s!"DEFREF_NORANGE {c} {m}"
"""


def defs(tid, seed):
    """-> (text, meta): the source declarations (imported Lib./New. modules) of the constants in the gap statement, outer types of the
    hypotheses and the goal first, then every other constant in order of occurrence; projections/constructors map to their structure.
    Constants declared in the file prefix are skipped (the prompt shows that prefix in full). Whole declarations in this fixed order while
    the total stays within 8,000 characters (a declaration that does not fit is skipped; the first is cut to the cap if it alone exceeds it)."""
    th, rs, opts = board(tid); head, tk = true_prefix(tid)
    short = T.short(seed)
    src = head + th.stmt(seed) + " := by\n  sorry\n" + PROBE.replace("@@GAP@@", short)
    rc, out = lean(src)
    refs = re.findall(r"DEFREF (\S+) (\S+) (\d+) (\d+)", out); local = re.findall(r"DEFREF_LOCAL (\S+)", out)
    norange = re.findall(r"DEFREF_NORANGE (\S+) (\S+)", out)
    errs = [m for m in messages(out) if m[2] == "error"]
    meta = dict(tid=tid, gap=seed, rc=rc, errors=[f"{l}: {t[:200]}" for l, c, s, t in errs][:5], local=local, norange=norange, refs=[], skipped=[])
    parts = []; used = 0
    for name, mod, a, b in refs:
        path = mod.replace(".", "/") + ".lean"; L = open(os.path.join(B.GRH_LOCAL, path)).read().split("\n")
        txt = f"-- {name}: {path}, lines {a}-{b}\n" + "\n".join(L[int(a) - 1:int(b)]).rstrip() + "\n"
        if used + len(txt) + 1 <= DEFCAP: parts.append(txt); used += len(txt) + 1; meta["refs"].append([name, path, int(a), int(b), len(txt)])
        elif not parts: txt = txt[:DEFCAP]; parts.append(txt); used = DEFCAP; meta["refs"].append([name, path, int(a), int(b), len(txt), "cut"])
        else: meta["skipped"].append([name, path, int(a), int(b), len(txt)])
    meta["chars"] = used; meta["probe_ok"] = not errs and "DEFREF" in out or (not errs and rc == 0)
    return "\n".join(parts), meta


# ---- definitions, version 2 (approved 2 Jan after the pilot; DEV-based; used from the prompt lock on): the non-instance constants
# spelled in the gap's goal conclusion first (in order of appearance in the conclusion's text), then the outer types of its (non-instance)
# hypotheses, then every other constant (implicit constants and instances); same module filter, same 8,000-character cap and fill rule.
PROBE2 = r"""

open Lean Elab Command Meta in
#eval show CommandElabM Unit from do
  let env ← getEnv
  let n ← liftTermElabM <| realizeGlobalConstNoOverloadWithInfo (mkIdent `@@GAP@@)
  let some ci := env.find? n | throwError "DEFREF_MISSING"
  let (tys, heads) ← liftTermElabM <| forallTelescope ci.type fun xs g => do
    let mut ts : Array Expr := #[]
    let mut hs : Array Expr := #[]
    for x in xs do
      let t ← instantiateMVars (← inferType x)
      ts := ts.push t
      if (← x.fvarId!.getDecl).binderInfo != .instImplicit then hs := hs.push t
    return (ts.push (← instantiateMVars g), hs)
  let canon : Name → Name := fun c0 => Id.run do
    let mut c := c0
    if let some info := env.getProjectionFnInfo? c then c := info.ctorName.getPrefix
    if let some (.ctorInfo v) := env.find? c then c := v.induct
    if isAuxRecursor env c || isNoConfusion env c then c := c.getPrefix
    if let some (.recInfo _) := env.find? c then c := c.getPrefix
    while c.isInternalDetail && !c.getPrefix.isAnonymous do c := c.getPrefix
    return c
  for t in heads do
    if let some h := t.consumeMData.getAppFn.constName? then IO.println s!"DEFHEAD {canon h}"
  let mut order : Array Name := #[]
  for t in tys do
    if let some h := t.consumeMData.getAppFn.constName? then order := order.push h
  for t in tys do
    order := order ++ t.getUsedConstants
  let mut seen : NameSet := {}
  for c0 in order do
    let c := canon c0
    if seen.contains c then continue
    seen := seen.insert c
    let inst := if (← liftTermElabM <| Lean.Meta.isInstance c) then 1 else 0
    match env.getModuleIdxFor? c with
    | none => if (env.find? c).isSome then IO.println s!"DEFC {c} - 0 0 {inst}"
    | some idx =>
      let m := env.header.moduleNames[idx.toNat]!
      if m.getRoot == `Lib || m.getRoot == `New then
        match ← findDeclarationRanges? c with
        | some r => IO.println s!"DEFC {c} {m} {r.range.pos.line} {r.range.endPos.line} {inst}"
        | none => IO.println s!"DEFC {c} {m} 0 0 {inst}"
"""


def conclusion(stmt):
    """the text of a lemma statement after its binders (the first top-level `:` after the name), comments stripped."""
    s = B.S.strip_comments(stmt); m = re.search(r"(?:theorem|lemma)\s+\S+", s); s = s[m.end():]; d = 0
    for i, ch in enumerate(s):
        if ch in "([{⟨⦃": d += 1
        elif ch in ")]}⟩⦄": d -= 1
        elif ch == ":" and d == 0 and s[i + 1:i + 2] != "=": return s[i + 1:]
    return ""


def defs2(tid, seed, out=None):
    """-> (text, meta): version-2 order (see PROBE2). out: a saved probe output (re-use without Lean)."""
    th, rs, opts = board(tid); head, tk = true_prefix(tid)
    if out is None:
        rc, out = lean(head + th.stmt(seed) + " := by\n  sorry\n" + PROBE2.replace("@@GAP@@", T.short(seed)))
    else: rc = 0
    C = [dict(name=a, mod=b, a=int(c), b=int(d), inst=e == "1") for a, b, c, d, e in re.findall(r"DEFC (\S+) (\S+) (\d+) (\d+) ([01])", out)]
    heads = list(dict.fromkeys(re.findall(r"DEFHEAD (\S+)", out)))
    concl = conclusion(th.stmt(seed)); errs = [m for m in messages(out) if m[2] == "error"]
    def spelled(c):
        last = c["name"].split(".")[-1]; m = re.search(r"(?<![\w'])" + re.escape(last) + r"(?![\w'])", concl)
        return m.start() if m else None
    g1 = sorted([c for c in C if not c["inst"] and spelled(c) is not None], key=spelled)
    byname = {c["name"]: c for c in C}
    g2 = [byname[h] for h in heads if h in byname and not byname[h]["inst"] and byname[h] not in g1]
    g3 = [c for c in C if c not in g1 and c not in g2]
    meta = dict(tid=tid, gap=seed, version=2, rc=rc, errors=[f"{l}: {t[:200]}" for l, c_, s_, t in errs][:5], conclusion=concl[:600],
                local=[c["name"] for c in C if c["mod"] == "-"], norange=[c["name"] for c in C if c["mod"] != "-" and not c["a"]],
                groups={c["name"]: (1 if c in g1 else 2 if c in g2 else 3) for c in C if c["mod"] != "-"}, refs=[], skipped=[])
    parts = []; used = 0
    for c in g1 + g2 + g3:
        if c["mod"] == "-" or not c["a"]: continue
        path = c["mod"].replace(".", "/") + ".lean"; L = open(os.path.join(B.GRH_LOCAL, path)).read().split("\n")
        txt = f"-- {c['name']}: {path}, lines {c['a']}-{c['b']}\n" + "\n".join(L[c["a"] - 1:c["b"]]).rstrip() + "\n"
        rec = [c["name"], path, c["a"], c["b"], len(txt), meta["groups"][c["name"]]]
        if used + len(txt) + 1 <= DEFCAP: parts.append(txt); used += len(txt) + 1; meta["refs"].append(rec)
        elif not parts: txt = txt[:DEFCAP]; parts.append(txt); used = DEFCAP; meta["refs"].append(rec + ["cut"])
        else: meta["skipped"].append(rec)
    meta["chars"] = used; meta["probe_ok"] = not errs and bool(C); meta["probe_out"] = "\n".join(l for l in out.split("\n") if "DEFC" in l or "DEFHEAD" in l)
    return "\n".join(parts), meta


# ---------------------------------------------------------------- prompts
HEADER = """You are proving one lemma of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. The lemma (the target) is an open piece of a plan for the theorem `{thm}`. Below: the lists of statements from the development (available by name), the file up to the theorem, the board pieces that come right before the target in the checked file (each marked PROVED or NOT PROVED), and the target; then the source declarations of the development's constants that occur in the target's statement, and a progress report on the target."""
INSTR = {"D": "Prove the target lemma. Return the lemma with its complete proof in one Lean block.",
         "G": "First state and prove a general, reusable helper lemma under a new name from which the target follows, then prove the target by applying the helper by name. Return both in one Lean block."}
RULES_V1 = """The target lemma is `{n}`. In your proofs you may use Mathlib, the file's earlier declarations, the listed statements, and the board pieces marked PROVED (they come before your code in the checked file). NOT PROVED pieces are not available. Keep the target's name and statement unchanged. No `sorry`, `admit`, `native_decide` or new axioms. Output exactly one ```lean4 code block."""
RULES = """The target lemma is `{n}`. In your proofs you may use Mathlib, the file's earlier declarations, the listed statements, and the board pieces marked PROVED (they come before your code in the checked file). A piece marked NOT PROVED may be used only if your block also proves it (statement unchanged). Keep the target's name and statement unchanged. No `sorry`, `admit`, `native_decide` or new axioms. Output exactly one ```lean4 code block."""


def prompt(tid, seed, defs_txt, arm):
    th, rs, opts = board(tid); head, tk = true_prefix(tid); lib = F.tinfo(ITEMS[tid])[0]; thm = T.short(tk["name"])
    pieces = "\n\n".join(f"{th.stmt(m)} := by\n  sorry  -- {'PROVED' if m in rs else 'NOT PROVED'}" for m in avail(th, seed))
    dsec = ("Source declarations of the development's constants in the target's statement (from imported files):\n```lean4\n" + defs_txt + "```"
            if defs_txt.strip() else "Source declarations of the development's constants in the target's statement: none outside the file shown above.")
    return (HEADER.replace("{thm}", thm) + "\n\n```lean4\n" + lib + head + (pieces + "\n\n" if pieces else "") + th.stmt(seed) +
            " := by\n  sorry  -- the target\n```\n\n" + dsec + "\n\n" + F.report_item(th, seed, rs) + "\n\n" + INSTR[arm] + "\n\n" + RULES.replace("{n}", seed))


# ---------------------------------------------------------------- answers -> assembled root files -> verdicts
WRAP = re.compile(r"^(namespace\s+\S+|end(\s+\S+)?|section(\s+\S+)?|import\s+.*)\s*$")


def parse_answer(text, seed):
    """-> (blocks, info). blocks: [(kind, name, text)] in the answer's order; kind 'target' (text = the answer's proof only), 'helper'
    (a theorem/lemma under a new name), 'other' (def/instance/open/... kept verbatim). Top-level namespace/section/end/import lines dropped."""
    cbs = re.findall(r"```lean4?[^\n]*\n(.*?)```", text, re.S)
    if not cbs: return None, dict(err="no lean block")
    tb = [c for c in cbs if re.search(r"(?:theorem|lemma)\s+(?:\S*\.)?" + re.escape(T.short(seed)) + r"(?![\w'.])", c)]
    code = (tb or cbs)[-1]; dropped = [l for l in code.split("\n") if WRAP.match(l)]
    code = "\n".join(l for l in code.split("\n") if not WRAP.match(l))
    out, info = [], dict(dropped_lines=dropped, stmt_same=None)
    for b in B.blocks(code.strip("\n")):
        sd = B.split_decl(b); m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0]) if sd else None
        if m and T.short(m.group(1)) == T.short(seed):
            info["answer_stmt"] = (sd[0] + sd[1]).strip(); out.append(("target", seed, sd[2]))
        elif m: out.append(("helper", T.short(m.group(1)), b.strip("\n")))
        elif b.strip(): out.append(("other", None, b.strip("\n")))
    if not any(k == "target" for k, _, _ in out):
        return None, dict(info, err="no proof of the target in the block", orphan_helpers=[(n, t) for k, n, t in out if k == "helper"])
    return out, info


def search_positions(src, a, b):
    """(line, col) of every exact?/apply? in file lines a..b (1-based), comments stripped per line for the match."""
    pos = []
    for i, l in enumerate(src.split("\n")[a - 1:b], start=a):
        for m in F.SEARCH_TAC.finditer(l.split("--")[0]): pos.append((i, m.start()))
    return pos


def assemble(tid, seed, pid, blocks, connector=None):
    """-> (src, meta). connector: list of helper names -> the target's proof is the connector instead of the answer's proof."""
    th, rs, opts = board(tid); head, tk = true_prefix(tid)
    root = F.decls_of(tk["stmt"] + " := by trivial")[0][0]
    order = th._closure(rs, [n for n in th.all_nodes() if n in rs])
    pieces = [n for k, n, _ in blocks if k == "piece"]       # NOT PROVED board pieces the answer proves (version-2 rule)
    r = extend(th, rs, opts, seed, pieces); p = th.P(pid); cl = th._closure(r, p["deps"]); assert seed in cl, (tid, seed, pid)
    tail = [n for n in cl if n not in rs and n != seed and n not in pieces]
    blk = lambda rr, n: th.stmt(n) + " := " + rr[n][1].strip() + "\n\n"
    src = head + "".join(blk(rs, n) for n in order) + "section RedesignAnswer\n\n"
    ranges = []; known = set(th.all_nodes())
    def add(kind, name, text, stmt=None):
        nonlocal src
        a = src.count("\n") + 1; src += text.rstrip() + "\n\n"; ranges.append(dict(kind=kind, name=name, a=a, b=src.count("\n") - 1, stmt=stmt))
    for kind, name, text in blocks:
        if kind == "target":
            if connector is None: add("target", seed, th.stmt(seed) + " :=" + text.rstrip(), th.stmt(seed))
        elif kind == "piece": add("piece", name, th.stmt(name) + " :=" + text.rstrip(), th.stmt(name))
        else: add(kind, name, text)
    if connector is not None:
        add("target", seed, th.stmt(seed) + " := by\n  first\n" + "".join(f"  | exact {h}\n  | (apply {h} <;> (first | rfl | assumption))\n" for h in connector) +
            '  | fail "CONNECTOR_MISS"')
    src += "end RedesignAnswer\n\n"
    gs = ranges[0]["a"] if ranges else src.count("\n"); ge = src.count("\n")
    src += "".join(blk(r, n) for n in tail) + tk["stmt"] + " := " + p["asm"].strip() + "\n\n"
    helpers = [n for k, n, _ in blocks if k == "helper"]
    src += "".join(f"#print axioms {n}\n" for n in [root, seed] + helpers)
    return src, dict(root=root, head=head, stmt=tk["stmt"], tstmt=th.stmt(seed), ranges=ranges, gap_start=gs, gap_end=ge, tail=tail, route=pid,
                     helpers=helpers, pieces=pieces)


def verdict(src, meta, rc, out):
    """the strict verdict of one compiled root file (before the kernel re-check)."""
    ms = messages(out); errs = [(l, t) for l, c, s, t in ms if s == "error"]
    sor = [l for l, c, s, t in ms if s == "warning" and "declaration uses 'sorry'" in t.replace("`", "'")]
    gs, ge = meta["gap_start"], meta["gap_end"]; k = killed(rc, out)
    ax = {}
    for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out):
        ax[n_.split(".")[-1]] = {a.strip() for a in (a_ or "").split(",") if a.strip()}
    per = []
    for g in meta["ranges"]:
        e = [t for l, t in errs if g["a"] <= l <= g["b"]]
        per.append(dict(g, ok=not e and not any(g["a"] <= l <= g["b"] for l in sor) and not k, first_error=(e[0][:300] if e else "")))
    before = [t for l, t in errs if l < gs]; inside = [t for l, t in errs if gs <= l <= ge]; after = [t for l, t in errs if l > ge]
    strict = []
    if not src.startswith(meta["head"]): strict.append("file does not start with the true prefix")
    if src.count(meta["stmt"]) != 1: strict.append(f"true statement occurs {src.count(meta['stmt'])} times")
    if B.S.BANNED.search(B.S.strip_comments(src[len(meta["head"]):])): strict.append("banned token after the prefix")
    rootax = ax.get(meta["root"].split(".")[-1])
    gap_ok = not k and not inside and not any(gs <= l <= ge for l in sor) and not before
    if k and not errs: cls = "TIMEOUT"
    elif before: cls = "CONTEXT_ERROR"
    elif inside: cls = "GAP_ERROR"
    elif k: cls = "TIMEOUT"
    elif after or rc != 0 or sor: cls = "ROOT_ERROR"
    elif strict: cls = "STRICT_FAIL"
    elif rootax is None or rootax - STD: cls = "AXIOMS"
    else: cls = "WIN"
    return dict(cls=cls, gap_composable=gap_ok, rc=rc, killed=k, errors_before=len(before), errors_gap=len(inside), errors_after=len(after),
                sorry=len(sor), first_error=(errs[0][1][:300] if errs else ""), root_axioms=sorted(rootax) if rootax is not None else None,
                strict=strict, blocks=per)


def substitute(blocks, src, meta, out):
    """replace each exact?/apply? in the answer by Lean's closing suggestion at that position; None if any has none."""
    pos = search_positions(src, meta["gap_start"], meta["gap_end"])
    if not pos: return blocks, []
    sug = {}
    for l, c, s, t in messages(out):
        if "Try this" in t:
            m = F.TRY_MSG.search("Try this:" + t.split("Try this:", 1)[1]) if "Try this:" in t else None
            if m:
                ls = [x.strip() for x in m.group(1).split("\n") if x.strip()]; s_ = re.sub(r"^\[apply\]\s*", "", ls[0]) if ls else ""; k = 1
                while k < len(ls) and not ls[k].startswith("[apply]"): s_ += " " + ls[k]; k += 1
                sug[(l, c)] = s_
    # (fix, 2 Jan, during CONFIRMATION; applied uniformly by re-scoring): in a file whose answer section compiles clean, a search call with no
    # suggestion never ran (e.g. an unused `first` branch; the E0 audit's convention): it stays as written. A partial suggestion fails.
    if any(p in sug and "?_" in sug[p] for p in pos): return None, [sug.get(p) for p in pos]
    if not any(p in sug for p in pos): return blocks, [None for p in pos]
    pos = [p for p in pos if p in sug]
    L = src.split("\n"); repl = collections.defaultdict(list)
    for (l, c) in pos:
        m = F.SEARCH_TAC.match(L[l - 1], c); repl[l].append((c, c + len(m.group(0)), sug[(l, c)]))
    newb = []; notes = [sug[p] for p in pos]
    assert len(blocks) == len(meta["ranges"])
    for (kind, name, text), g in zip(blocks, meta["ranges"]):
        seg = L[g["a"] - 1:g["b"]]
        for l in sorted(repl):
            if g["a"] <= l <= g["b"]:
                s = seg[l - g["a"]]
                for c0, c1, rep in sorted(repl[l], reverse=True): s = s[:c0] + rep + s[c1:]
                seg[l - g["a"]] = s
        t2 = "\n".join(seg)
        if kind in ("target", "piece"):
            assert t2.startswith(g["stmt"] + " :="); t2 = t2[len(g["stmt"]) + 3:]
        newb.append((kind, name, t2))
    return newb, notes


def score(tid, seed, routes, arm, text, tag=""):
    """the primary verdict of one answer: solved iff some route's assembled file is WIN and passes the kernel re-check (G: with the
    connector if needed). Returns (verdict row, helper rows)."""
    th, rs, opts = board(tid)
    blocks, info = parse_answer(text, seed)
    row = dict(tid=tid, arm=arm, gap=seed, tag=tag, **{k: v for k, v in info.items() if k not in ("answer_stmt", "orphan_helpers")})
    if info.get("answer_stmt") is not None: row["stmt_same"] = F.nz(info["answer_stmt"]) == F.nz(th.stmt(seed))
    if blocks is None:      # a helper but no target proof: kept (raw answer stays in answers/) for the post-study apprentice test only
        orphans = [dict(tid=tid, arm=arm, tag=tag, name=n, statement=((B.split_decl(t) or ("", "", ""))[0] + (B.split_decl(t) or ("", "", ""))[1]).strip() or t[:2000],
                        proof=(B.split_decl(t) or ("", "", ""))[2], lean_ok=None, first_error="", apprentice_only=True,
                        label="helper present, no target proof parsed: post-study apprentice test only, never scored as a solve")
                   for n, t in info.get("orphan_helpers", [])]
        return dict(row, solved=False, gap_composable=False, why=info["err"], apprentice_only_helpers=len(orphans)), orphans
    known = set(th.all_nodes()); short = {T.short(n): n for n in known}
    ans = "\n".join(t for _, _, t in blocks)
    if B.S.BANNED.search(B.S.strip_comments(ans)): return dict(row, solved=False, gap_composable=False, why="banned token in the answer"), []
    # a declaration named like a board piece (version-2 rule): a NOT PROVED piece the answer proves is kept under the board's unchanged
    # statement with the answer's proof; a PROVED piece is dropped (its verified proof is already in the file)
    b2 = []; row["pieces_proved"] = []; row["proved_pieces_dropped"] = []
    for k, n, t in blocks:
        if k == "helper" and T.short(n) in short:
            m = short[T.short(n)]; sd = B.split_decl(t)
            if m in rs or m == seed or not sd: row["proved_pieces_dropped"].append(m); continue
            b2.append(("piece", m, sd[2])); row["pieces_proved"].append(dict(name=m, stmt_same=F.nz(sd[0] + sd[1]) == F.nz(th.stmt(m))))
        else: b2.append((k, n, t))
    blocks = b2
    def run_file(pid, bl):
        """one assembled root file for these answer blocks: compile; search calls in the answer substituted from this single file (a call
        with no suggestion in a clean answer section never ran and stays; a partial suggestion fails), then re-assembled and re-checked;
        kernel re-check if WIN. original_rule_pass: every search position got a suggestion (the rule before the 2 Jan fix)."""
        src, meta = assemble(tid, seed, pid, bl); rc, out = lean(src); notes = []; used = bl
        stotal = len(search_positions(src, meta["gap_start"], meta["gap_end"])); ssub = 0
        if stotal:
            v0 = verdict(src, meta, rc, out)
            if v0["errors_before"] or v0["errors_gap"] or v0["killed"] or not v0["gap_composable"]:
                notes = ["answer section does not compile with its search calls; no substitution"]
            else:
                b2, notes = substitute(bl, src, meta, out)
                if b2 is None:
                    return dict(route=pid, cls="SEARCH_UNSUBSTITUTED", notes=notes, gap_composable=False, killed=False, blocks=[],
                                search_total=stotal, search_substituted_n=0, original_rule_pass=False), bl
                ssub = sum(1 for x in notes if x)
                if b2 is not bl: used = b2; src, meta = assemble(tid, seed, pid, b2); rc, out = lean(src)
        v = verdict(src, meta, rc, out); v.update(route=pid, search_substituted=notes, search_total=stotal, search_substituted_n=ssub,
                                                  original_rule_pass=(ssub == stotal))
        if v["cls"] == "WIN":
            krc, kout = lean(src, kernel=True); v["kernel_ok"] = "KC_RC 0" in kout; v["kernel_tail"] = kout[-300:]
            if v["kernel_ok"]: v["src"] = src[len(meta["head"]):]
        return v, used
    CONN = lambda hs: " by\n  first\n" + "".join(f"  | exact {h}\n  | (apply {h} <;> (first | rfl | assumption))\n" for h in hs) + '  | fail "CONNECTOR_MISS"'
    runs = []; helper_rows = []; solved = False; composable = False; conn = None; orig_ok = None
    for pid in routes:
        v, used = run_file(pid, blocks)
        if v["cls"] == "SEARCH_UNSUBSTITUTED": runs.append(v); continue
        if not helper_rows:
            for g in v["blocks"]:
                if g["kind"] == "piece":
                    helper_rows.append(dict(tid=tid, arm=arm, tag=tag, kind="board_piece", name=g["name"], statement=th.stmt(g["name"]),
                                            proof=next(t for k, n, t in blocks if k == "piece" and n == g["name"]), lean_ok=g["ok"],
                                            first_error=g["first_error"], route=pid))
                if g["kind"] == "helper":
                    txt = next(t for k, n, t in blocks if k == "helper" and n == g["name"]); sd = B.split_decl(txt)
                    helper_rows.append(dict(tid=tid, arm=arm, tag=tag, name=g["name"], statement=(sd[0] + sd[1]).strip() if sd else txt[:2000],
                                            proof=(sd[2] if sd else ""), deps=sorted(m for m in known if F.uses(m, sd[2] if sd else txt)),
                                            lean_ok=g["ok"], first_error=g["first_error"], route=pid))
        composable = composable or v["gap_composable"]
        if v["cls"] == "WIN" and v.get("kernel_ok"): solved = True; orig_ok = v["original_rule_pass"]
        runs.append({k: x for k, x in v.items() if k != "blocks"} | dict(blocks=[{k: x for k, x in g.items() if k in ("kind", "name", "ok", "first_error")} for g in v["blocks"]]))
        if solved: break
        # G's connector: a helper checks but the target proof fails; the connector file gets the same search handling (helpers included)
        tg = next((g for g in v["blocks"] if g["kind"] == "target"), None)
        okh = [g["name"] for g in v["blocks"] if g["kind"] == "helper" and g["ok"]]
        if arm == "G" and okh and tg and not tg["ok"] and not v["killed"]:
            bc = [b for b in used if b[0] != "target"] + [("target", seed, CONN(okh))]
            v2, _ = run_file(pid, bc)
            ok2 = v2["cls"] == "WIN" and bool(v2.get("kernel_ok"))
            conn = dict(route=pid, helpers=okh, cls=v2["cls"], kernel_ok=v2.get("kernel_ok"), first_error=v2.get("first_error", ""), src=v2.get("src"),
                        gap_composable=v2["gap_composable"], original_rule_pass=bool(v["original_rule_pass"] and v2["original_rule_pass"]))
            if ok2: orig_ok = conn["original_rule_pass"]; break
    conn_solved = bool(conn and conn["cls"] == "WIN" and conn.get("kernel_ok"))
    return dict(row, solved=solved or conn_solved, solved_without_connector=solved, connector=conn, connector_solved=conn_solved and not solved,
                original_rule_pass=orig_ok if (solved or conn_solved) else None, scorer="v2 (search fix, 2 Jan)",
                gap_composable=composable or bool(conn and conn["gap_composable"]), gap_composable_without_connector=composable, runs=runs), helper_rows


# ---------------------------------------------------------------- modes
PHASES = ["pilot", "dev1", "conf1", "dev2", "conf2", "calexp"]
def spec(): return json.load(open(os.path.join(OUT, "spec.json")))
def ptext(tid, arm): return open(os.path.join(OUT, f"prompts/t{tid}_{arm}.txt")).read()


def freeze():
    rows = choose_roots(); sp = split(rows); diffs = compare_expected(rows, sp)
    json.dump(rows, open(os.path.join(OUT, "roots.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(sp, open(os.path.join(OUT, "split.json"), "w"), indent=1, ensure_ascii=False)
    print("DEV", sp["dev"], "\nCONFIRMATION", sp["confirmation"], "\nmixed groups", [g["roots"] for g in sp["groups"] if g["mixed"]],
          "\nearlier same-file roots in the true prefix", {t: r["earlier"] for t, r in sp["roots"].items() if r["earlier"]}, flush=True)
    if diffs:
        print("DIFFERENCES FROM THE REVIEW'S expected.json (stop; no calls):\n  " + "\n  ".join(diffs)); sys.exit(2)
    print("roots.json and split.json agree with the review's expected.json", flush=True)
    os.makedirs(os.path.join(OUT, "defs"), exist_ok=True); os.makedirs(os.path.join(OUT, "prompts"), exist_ok=True)
    for r in rows: board(r["tid"])
    with cf.ThreadPoolExecutor(12) as ex: D = dict(zip([r["tid"] for r in rows], ex.map(lambda r: defs(r["tid"], r["gap"]), rows)))
    P = {}
    for r in rows:
        t = r["tid"]; txt, meta = D[t]
        open(os.path.join(OUT, f"defs/t{t}.lean"), "w").write(txt); json.dump(meta, open(os.path.join(OUT, f"defs/t{t}.json"), "w"), indent=1)
        for arm in "DG":
            pr = prompt(t, r["gap"], txt, arm); open(os.path.join(OUT, f"prompts/t{t}_{arm}.txt"), "w").write(pr)
            P[f"t{t}_{arm}"] = dict(sha256=sha(pr), chars=len(pr))
        print(f"t{t:2d} {r['role']:11s} defs {meta['chars']:5d} chars, {len(meta['refs'])} decls ({len(meta['skipped'])} skipped, "
              f"{len(meta['local'])} local) errors {meta['errors'][:1]}  prompt {P[f't{t}_D']['chars']} chars", flush=True)
    budget = {t: (1 if t in CAL | EXPL else 2) for t in ROOTS}
    S = dict(test="paired obligation-redesign test", approved="2 Jan 2027, by the user via the independent review", tag=TAG, cap_usd=CAP,
             model="opus (claude -p --model opus --tools '' --strict-mcp-config)", effort="high (OPUS_EFFORT, fixed for the run)",
             max_output_tokens="the CLI default, identical for both arms", lean_options=POPT + " -M 16000 -j 2, 1,180 s per check",
             roots=ROOTS, calibration=sorted(CAL), exploratory=sorted(EXPL), novel=[t for t in ROOTS if t not in CAL | EXPL],
             dev=sp["dev"], confirmation=sp["confirmation"], calls_per_arm=budget,
             gap_rule="among the root's single-gap seeds in original59.json, the smallest sha256(f'{tid}:{seed}')",
             split_rule="groups = full source file path; groups in sha256(path) order; whole groups into DEV until it holds >= 8 novel roots",
             review_check="roots.json/split.json identical to independent-review/redesign/expected.json (gap, routes, stage, group, earlier, "
                          "source, statement, hash, helper count)",
             arms=INSTR, header=HEADER, rules=RULES,
             context="form B: HEADER; one lean4 block = library-wide list + file list (fps.tinfo lib) + the TRUE file prefix (original file up to "
                     "the theorem's doc comment) + the board pieces avail(gap) as `stmt := by sorry -- PROVED/NOT PROVED` (PROVED = rule-verified) "
                     "+ the gap statement := by sorry; the retrieved definitions; the progress report (fps.report_item); the arm's instruction "
                     "line; RULES",
             definitions="one Lean probe per root (the gap statement elaborated after the true prefix): constants of the hypotheses' outer "
                         "types and the goal's head first, then all constants in order of occurrence; projections/constructors/recursors/"
                         "internal names mapped to their declaration; kept if declared in an imported Lib./New. module (constants declared in "
                         "the file prefix are skipped: the prompt shows the prefix in full); source text by findDeclarationRanges?; whole "
                         "declarations in that fixed order while the total stays <= 8,000 characters (a declaration that does not fit is skipped; "
                         "the first is cut to the cap if it alone exceeds it); defs/t{tid}.lean + .json",
             connector="G only, Lean only, logged separately: if a helper checks in the assembled file but the target proof fails, the target "
                       "is tried as `first | exact H | (apply H <;> (first | rfl | assumption))` over the checked helpers, then `fail`",
             scoring="PRIMARY per call: the answer's helpers (kept verbatim; new names only) and the target (the board's unchanged statement + "
                     "the answer's proof) inside `section RedesignAnswer` in the assembled root file: true prefix, all rule-verified board "
                     "pieces (dependency order), the answer, the pieces the gap unlocks (search-free options), the unchanged theorem := its "
                     "plan's assembly, #print axioms; every gap route tried. Solved = clean compile (no error, no sorry), root axioms "
                     "standard only, strict audit (starts with the true prefix, theorem statement once, no banned token after the prefix), "
                     "kernel re-check (leanchecker on the compiled .olean). exact?/apply? in the answer: replaced by Lean's closing "
                     "suggestion at that position, then re-checked (no suggestion = fail). Per root and arm: solved if any call solves. "
                     "SECONDARY: gap lemma composable (no error/sorry in the answer section and none before it); G with vs without the "
                     "connector; cost per arm.",
             primary_test="CONFIRMATION novel roots only; paired exact McNemar G vs D, two-sided; pilot size ~17: report discordant counts; "
                          "G is worth scaling only if G-only > D-only",
             call_order=["pilot: t6 D1+G1 and the first DEV root D1+G1", "dev1: DEV call-1 pairs", "lock: prompts frozen (committed)",
                         "conf1: CONFIRMATION call-1 pairs", "dev2: DEV call-2 pairs", "conf2: CONFIRMATION call-2 pairs",
                         "calexp: exploratory t11, t31, t47 (1 call per arm; t6's single pair is the pilot's)"],
             primary_calls_rule="the primary endpoint uses both calls per arm only if every CONFIRMATION root has both pairs; otherwise it uses "
                                "the first pair only",
             positive_control="zero cost, before the pilot: the review's known-good t6 route-9 solution (bridge6/blind/runs/t6-1-register-"
                              "name.lean: helper portable_bridge + neg_mem_flipSpace_Gamma_iff_route9_1) scored as a G answer at gap "
                              "route9_1 (route r9); plus the standalone bridge6/recovered.lean through the same strict audit and kernel "
                              "re-check; both must score solved. t6's frozen gap is step2 on plan p0, not route9_1: a t6 miss is not a "
                              "pipeline failure.",
             notes=["t4, t7 and t8 have t6 earlier in their source file (t6's proof is in their true prefix); the review reports a "
                    "sensitivity analysis without that group",
                    "mixed groups (calibration/exploratory with novel roots): " + json.dumps([g["roots"] for g in sp["groups"] if g["mixed"]]),
                    "roots whose true prefix contains an earlier same-file root's proof: " + json.dumps({t: r["earlier"] for t, r in sp["roots"].items() if r["earlier"]}),
                    "prompt changes are allowed only during DEV and must be committed before CONFIRMATION (mode lock)"],
             prompts=P, prompts_locked=False,
             files={k: sha(open(v).read()) for k, v in [("original59.json", ORIG59), ("expected.json", EXPECTED), ("redesign.py", __file__)]},
             tree_sha256={t: O59[t]["tree_sha256"] for t in ROOTS}, frozen_at=time.strftime("%Y-%m-%d %H:%M:%S"))
    json.dump(S, open(os.path.join(OUT, "spec.json"), "w"), indent=1, ensure_ascii=False)
    print("spec.json written", flush=True)


def control():
    """zero-cost positive control (the review's known-good t6 route-9 solution); must score solved."""
    bl = os.path.join(REV, "transition-pilot/bridge6/blind/runs/t6-1-register-name.lean"); txt = open(bl).read()
    dec = {T.short(n): d for n, d in F.decls_of(txt)}
    ans = "```lean4\n" + "\n\n".join((dec[k][0] + dec[k][1]).rstrip() + " :=" + dec[k][2].rstrip()
                                     for k in ["portable_bridge", "neg_mem_flipSpace_Gamma_iff_route9_1"]) + "\n```"
    seed = "neg_mem_flipSpace_Gamma_iff_route9_1"; th, rs, opts = board(6)
    g = next(g for g in O59[6]["gaps"] if g["seed"] == seed)
    v, hs = score(6, seed, g["routes"], "G", ans, tag="control")
    print("named-call control:", v["solved"], [(r["route"], r["cls"], r.get("kernel_ok"), r["first_error"][:150]) for r in v["runs"]], flush=True)
    # the standalone recovered file: compile, strict audit, axioms, kernel
    rec = open(os.path.join(REV, "transition-pilot/bridge6/recovered.lean")).read(); head, tk = true_prefix(6)
    rc, out = lean(rec); ms = messages(out); errs = [t for l, c, s, t in ms if s == "error"]
    sor = [l for l, c, s, t in ms if s == "warning" and "sorry" in t]
    ax = dict((n_.split(".")[-1], {a.strip() for a in (a_ or "").split(",") if a.strip()})
              for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out))
    root = F.decls_of(tk["stmt"] + " := by trivial")[0][0]; strict = []
    if not rec.startswith(head.rstrip()): strict.append("does not start with the true prefix")
    if rec.count(tk["stmt"]) != 1: strict.append(f"statement occurs {rec.count(tk['stmt'])} times")
    if B.S.BANNED.search(B.S.strip_comments(rec[len(head.rstrip()):])): strict.append("banned token after the prefix")
    kok = None
    if not errs and not sor and rc == 0 and not strict and ax.get(root, {"x"}) <= STD:
        krc, kout = lean(rec, kernel=True); kok = "KC_RC 0" in kout
    rv = dict(rc=rc, errors=errs[:2], sorry=len(sor), strict=strict, root_axioms=sorted(ax.get(root, [])), kernel_ok=kok)
    rv["solved"] = bool(kok)
    print("recovered.lean control:", rv, flush=True)
    res = dict(named_call=v, named_call_helpers=hs, recovered=rv, passed=bool(v["solved"] and rv["solved"]), t=time.strftime("%Y-%m-%d %H:%M:%S"))
    json.dump(res, open(os.path.join(OUT, "control.json"), "w"), indent=1, ensure_ascii=False)
    print("POSITIVE CONTROL", "PASSED" if res["passed"] else "FAILED", flush=True)
    return res["passed"]


def jobs_for(phase, S):
    roots = {r["tid"]: r for r in json.load(open(os.path.join(OUT, "roots.json")))}
    dev, conf = S["dev"], S["confirmation"]
    plan = {"pilot": [(6, 1), (dev[0], 1)], "dev1": [(t, 1) for t in dev], "conf1": [(t, 1) for t in conf], "dev2": [(t, 2) for t in dev],
            "conf2": [(t, 2) for t in conf], "calexp": [(t, 1) for t in sorted(EXPL)]}[phase]
    return [(t, arm, k, roots[t]) for t, k in plan for arm in "DG"]


def run(phase):
    S = spec(); assert phase in PHASES
    if phase not in ("pilot", "dev1") and not S.get("prompts_locked"): sys.exit("prompts are not locked: run `lock` (and commit) before CONFIRMATION")
    if not json.load(open(os.path.join(OUT, "control.json"))).get("passed"): sys.exit("the positive control has not passed")
    for t_arm, v in S["prompts"].items():
        t, arm = t_arm[1:].split("_"); assert sha(ptext(int(t), arm)) == v["sha256"], f"prompt {t_arm} differs from spec.json"
    for t in ROOTS: board(t)           # every board loaded before F.D is switched and before any thread starts (no board() call later)
    os.environ["OPUS_TAG"] = TAG; os.environ["OPUS_EFFORT"] = "high"
    F.CAP_USD = CAP; F.BUDGET = 10 ** 12; F.D = OUT
    done = {(c["tid"], c["arm"], c["k"]) for c in jl(os.path.join(OUT, "calls.jsonl")) if c.get("answer_file")}
    scored = {(v["tid"], v["arm"], v["k"]) for v in jl(os.path.join(OUT, "verdicts.jsonl"))}
    J = jobs_for(phase, S); os.makedirs(os.path.join(OUT, "answers"), exist_ok=True)
    print(f"{phase}: {len(J)} calls planned, {sum((t, a, k) in done for t, a, k, _ in J)} already made; tag total ${F.tag_spent():.2f} of ${CAP}", flush=True)
    sc = cf.ThreadPoolExecutor(8); futs = []
    def score_one(t, arm, k, r, af, call):
        try:
            v, hs = score(t, r["gap"], r["routes"], arm, open(af).read(), tag=f"t{t}_{arm}_{k}")
        except Exception as e:
            v, hs = dict(tid=t, arm=arm, gap=r["gap"], solved=False, gap_composable=False, why=f"scorer exception {e!r}"[:300], scorer_error=True), []
        v.update(k=k, phase=call["phase"], cost=call.get("cost"))
        W("verdicts.jsonl", v)
        for h in hs: W("helpers.jsonl", dict(h, k=k))
        print(f"  VERDICT t{t} {arm}{k}: solved={v['solved']} composable={v.get('gap_composable')} connector={v.get('connector_solved')} "
              f"{[(x.get('route'), x.get('cls')) for x in v.get('runs', [])]} {v.get('why', '')}", flush=True)
    def call_one(job):
        t, arm, k, r = job; af = os.path.join(OUT, f"answers/t{t}_{arm}_{k}.txt")
        if (t, arm, k) in done:
            call = next(c for c in jl(os.path.join(OUT, "calls.jsonl")) if (c["tid"], c["arm"], c["k"]) == (t, arm, k))
        else:
            pr = ptext(t, arm); t0 = time.time()
            with gate_lock:       # conservative gate (review, 2 Jan): up to 4 calls in flight, so no new call once the remaining tag
                tot, mx = tag_total_max()   # budget is below max(4 x the largest single call so far, $3)
                need = max(4 * mx, 3.0); stop = None if CAP - tot >= need else f"remaining ${CAP - tot:.2f} < ${need:.2f} (4 x largest call ${mx:.2f}, min $3)"
            if stop is None:
                try: o = F.ocall(f"rd_{arm}", t, f"redesign_{arm}", pr)
                except F.BudgetStop as e: o, stop = None, str(e)
            us = list(getattr(B._ouse, "all", None) or []) if stop is None else []
            if stop:
                W("calls.jsonl", dict(tid=t, arm=arm, k=k, phase=phase, budget_stop=stop, t=time.strftime("%H:%M:%S")))
                print(f"  BUDGET STOP t{t} {arm}{k}: {stop}", flush=True); return
            open(af, "w").write(o)
            call = dict(tid=t, arm=arm, k=k, phase=phase, gap=r["gap"], prompt_sha256=sha(pr), defs_sha256=sha(open(os.path.join(OUT, f"defs/t{t}.lean")).read()),
                        cost=round(sum(u["cost"] for u in us), 4), ctx=sum(u["ctx"] for u in us), out=sum(u["out"] for u in us), billed_attempts=len(us),
                        empty=not o.strip(), answer_file=os.path.relpath(af, OUT), wall_s=round(time.time() - t0, 1), t=time.strftime("%H:%M:%S"),
                        prompt_version=S.get("prompt_version", 1))
            W("calls.jsonl", call)
            print(f"  CALL t{t} {arm}{k}: ${call['cost']:.3f} out {call['out']} tok, tag total ${F.tag_spent():.2f}", flush=True)
        if (t, arm, k) not in scored: futs.append(sc.submit(score_one, t, arm, k, r, af, call))
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(call_one, J))
    for f in futs: f.result()
    sc.shutdown(); report()


def apply_v2():
    """the approved DEV-based prompt change (2 Jan 2027, after the pilot; identical for both arms; never tuned on confirmation outcomes):
    (a) definitions version 2 (defs2: constants spelled in the goal conclusion first, then hypothesis types, then implicit constants and
    instances; same cap), (b) RULES: a NOT PROVED piece may be used only if the answer also proves it (scorer: such a piece is kept under
    the board's statement with the answer's proof). The pilot and the DEV first pairs keep their v1 prompts (prompts_v1/, defs_v1/)."""
    import shutil
    for d in ("defs", "prompts"):
        if not os.path.exists(os.path.join(OUT, d + "_v1")): shutil.copytree(os.path.join(OUT, d), os.path.join(OUT, d + "_v1"))
    P2 = json.load(open(os.path.join(OUT, "probe2_out.json"))); rows = json.load(open(os.path.join(OUT, "roots.json")))
    S = spec(); P = {}; L = ["root  role         v1: kept/skipped chars | v2: kept/skipped chars | newly kept (group) | no longer kept"]
    for r in rows:
        t = r["tid"]; txt, meta = defs2(t, r["gap"], out=P2[str(t)]["out"]); assert meta["probe_ok"], t
        m1 = json.load(open(os.path.join(OUT, f"defs_v1/t{t}.json")))
        open(os.path.join(OUT, f"defs/t{t}.lean"), "w").write(txt); json.dump(meta, open(os.path.join(OUT, f"defs/t{t}.json"), "w"), indent=1)
        for arm in "DG":
            pr = prompt(t, r["gap"], txt, arm); open(os.path.join(OUT, f"prompts/t{t}_{arm}.txt"), "w").write(pr); P[f"t{t}_{arm}"] = dict(sha256=sha(pr), chars=len(pr))
        k1 = {x[0] for x in m1["refs"]}; k2 = {x[0]: x[5] for x in meta["refs"]}
        new = [f"{n.split('.')[-1]}({g})" for n, g in k2.items() if n not in k1]; gone = [n.split(".")[-1] for n in k1 if n not in k2]
        L.append(f"t{t:<3d} {r['role']:11s}  {len(m1['refs']):3d}/{len(m1['skipped']):3d} {m1['chars']:5d} | {len(meta['refs']):3d}/{len(meta['skipped']):3d} "
                 f"{meta['chars']:5d} | {', '.join(new) or '-'} | {', '.join(gone) or '-'}")
    tot1 = sum(len(json.load(open(os.path.join(OUT, f"defs_v1/t{r['tid']}.json")))["skipped"]) for r in rows)
    tot2 = sum(len(json.load(open(os.path.join(OUT, f"defs/t{r['tid']}.json")))["skipped"]) for r in rows)
    chk = {}
    for t, names in [(2, ["modKernel", "fourierDatum", "flipPoly"]), (43, ["IsRepOfType"])]:
        for v in ("v1", "v2"):
            m = json.load(open(os.path.join(OUT, f"defs{'_v1' if v == 'v1' else ''}/t{t}.json"))); kept = {x[0].split(".")[-1] for x in m["refs"]}
            chk[f"t{t} {v}"] = {n: n in kept for n in names}
    L.append(f"skipped declarations, all 29 roots: v1 {tot1}, v2 {tot2}; named checks: {json.dumps(chk)}")
    open(os.path.join(OUT, "defs_v2_table.txt"), "w").write("\n".join(L) + "\n"); print("\n".join(L), flush=True)
    S.setdefault("prompts_v1", S["prompts"]); S["prompts"] = P; S["prompts_locked"] = False; S["prompt_version"] = 2
    S["prompt_change"] = dict(date=time.strftime("%Y-%m-%d %H:%M:%S"), approved="2 Jan 2027 by the user via the review, after the pilot",
        reason="DEV/pilot answers: t43 D asked for the definition of IsRepOfType (left out by the v1 order, which let section-variable types fill "
               "the cap); t2 D and G used a NOT PROVED piece; t10 D said its NOT PROVED pieces had to be proved first",
        what="(a) definitions v2: non-instance constants spelled in the gap's goal conclusion first (order of appearance), then the outer types "
             "of its non-instance hypotheses, then implicit constants and instances; same 8,000-character cap and fill rule (defs2, PROBE2). "
             "(b) one line in both prompts and the scorer: a piece marked NOT PROVED may be used only if the answer also proves it in the same "
             "block (statement unchanged); the whole root must still compile with verified facts plus the answer's own proofs",
        scope="pilot and DEV first pairs keep v1 (development data, unchanged; prompts_v1/, defs_v1/); DEV second pairs, CONFIRMATION and the "
              "exploratory roots use v2", table="defs_v2_table.txt", rules_v1=RULES_V1, rules=RULES)
    S["files"]["redesign.py"] = sha(open(__file__).read())
    json.dump(S, open(os.path.join(OUT, "spec.json"), "w"), indent=1, ensure_ascii=False); print("spec.json updated (prompt version 2, not yet locked)")


gate_lock = threading.Lock()
def tag_total_max():
    """(true tag total, largest single billed call) from the Opus ledger."""
    tot = mx = 0.0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("tag") == TAG: tot += r.get("cost", 0); mx = max(mx, r.get("cost", 0))
    return tot, mx


def lock_prompts():
    S = spec(); S["prompts"] = {f"t{t}_{arm}": dict(sha256=sha(ptext(t, arm)), chars=len(ptext(t, arm))) for t in ROOTS for arm in "DG"}
    S["prompts_locked"] = True; S["locked_at"] = time.strftime("%Y-%m-%d %H:%M:%S"); S["files"]["redesign.py"] = sha(open(__file__).read())
    json.dump(S, open(os.path.join(OUT, "spec.json"), "w"), indent=1, ensure_ascii=False); print("prompts locked")


def mcnemar(b, c):
    n = b + c
    if not n: return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def report():
    S = spec(); V = {}
    for v in jl(os.path.join(OUT, "verdicts.jsonl")): V[(v["tid"], v["arm"], v["k"])] = v
    for v in jl(os.path.join(OUT, "verdicts_rescored.jsonl")): V[(v["tid"], v["arm"], v["k"])] = v    # pre-fix calls re-scored (v1 kept raw)
    sens = sorted((t, a, k) for (t, a, k), v in V.items() if v["solved"] and v.get("original_rule_pass") is False)
    for key in sens: V[key] = dict(V[key], solved=False, sensitivity_only=True)      # PRIMARY counts only solves that pass the original rule
    C = [c for c in jl(os.path.join(OUT, "calls.jsonl")) if c.get("answer_file")]
    cost = collections.defaultdict(float)
    for c in C: cost[c["arm"]] += c.get("cost") or 0
    L = [f"obligation-redesign test ({TAG}), {time.strftime('%Y-%m-%d %H:%M')}: {len(C)} calls, ${sum(cost.values()):.2f} "
         f"(D ${cost['D']:.2f}, G ${cost['G']:.2f}); tag total ${F.tag_spent():.2f} of ${CAP}"]
    def cell(t, arm, ks):
        vs = [V.get((t, arm, k)) for k in ks]
        if any(v is None for v in vs): return None
        return dict(solved=any(v["solved"] for v in vs), composable=any(v.get("gap_composable") for v in vs),
                    noconn=any(v.get("solved_without_connector") for v in vs))
    for name, ts, nk in [("CALIBRATION", sorted(CAL), 1), ("DEV", S["dev"], 2), ("CONFIRMATION", S["confirmation"], 2), ("EXPLORATORY", sorted(EXPL), 1)]:
        L.append(f"\n{name}")
        for t in ts:
            s = []
            for arm in "DG":
                for k in range(1, nk + 1):
                    v = V.get((t, arm, k))
                    s.append(f"{arm}{k}:" + ("-" if v is None else ("SOLVED" + ("(conn)" if v.get("connector_solved") else "") if v["solved"] else
                                                                   ("gap" if v.get("gap_composable") else "no"))))
            L.append(f"  t{t:2d} " + " ".join(s))
    conf = S["confirmation"]
    both = all(cell(t, a, [1, 2]) is not None for t in conf for a in "DG")
    ks = [1, 2] if both else [1]
    pairs = [(t, cell(t, "D", ks), cell(t, "G", ks)) for t in conf]
    pairs = [(t, d, g) for t, d, g in pairs if d and g]
    b = sum(g["solved"] and not d["solved"] for t, d, g in pairs); c = sum(d["solved"] and not g["solved"] for t, d, g in pairs)
    L.append(f"\nPRIMARY (CONFIRMATION novel roots with complete pairs, calls {ks}): {len(pairs)} of {len(conf)} roots; solved D "
             f"{sum(d['solved'] for _, d, _ in pairs)}, G {sum(g['solved'] for _, _, g in pairs)}; G-only {b}, D-only {c}; exact McNemar "
             f"two-sided p = {mcnemar(b, c):.3f}")
    bc = sum(g["composable"] and not d["composable"] for t, d, g in pairs); cc = sum(d["composable"] and not g["composable"] for t, d, g in pairs)
    L.append(f"SECONDARY gap composable: D {sum(d['composable'] for _, d, _ in pairs)}, G {sum(g['composable'] for _, _, g in pairs)} "
             f"(G-only {bc}, D-only {cc}, p = {mcnemar(bc, cc):.3f}); G without the connector {sum(g['noconn'] for _, _, g in pairs)}")
    L.append(f"SENSITIVITY (solved only under the corrected search rule, not counted above): {sens or 'none'}")
    H = jl(os.path.join(OUT, "helpers.jsonl"))
    L.append(f"helpers extracted: {len(H)} ({sum(bool(h.get('lean_ok')) for h in H)} check in the assembled file; "
             f"{sum(bool(h.get('apprentice_only')) for h in H)} apprentice-only, unchecked); by arm " +
             str(dict(collections.Counter((h["arm"], h.get("lean_ok")) for h in H))))
    txt = "\n".join(L) + "\n"; open(os.path.join(OUT, "summary.txt"), "w").write(txt); print(txt, flush=True)


def rescore():
    """re-score the pre-fix calls (exactly the raw rows kept untouched in verdicts_v1.jsonl: pilot, DEV first pairs, CONFIRMATION first pairs)
    with the current scorer (the 2 Jan search fix; Lean only, no model calls) into verdicts_rescored.jsonl. report() uses the re-scored rows;
    a solve that the original rule would not accept (original_rule_pass False) is reported as a sensitivity, not in the primary."""
    roots = {r["tid"]: r for r in json.load(open(os.path.join(OUT, "roots.json")))}
    for t in ROOTS: board(t)
    F.D = OUT; out_p = os.path.join(OUT, "verdicts_rescored.jsonl")
    done = {(v["tid"], v["arm"], v["k"]) for v in jl(out_p)}
    rows = [v for v in jl(os.path.join(OUT, "verdicts_v1.jsonl")) if (v["tid"], v["arm"], v["k"]) not in done]
    calls = {(c["tid"], c["arm"], c["k"]): c for c in jl(os.path.join(OUT, "calls.jsonl")) if c.get("answer_file")}
    def one(v0):
        key = (v0["tid"], v0["arm"], v0["k"]); c = calls[key]; r = roots[v0["tid"]]
        try: v, _ = score(v0["tid"], r["gap"], r["routes"], v0["arm"], open(os.path.join(OUT, c["answer_file"])).read(), tag=f"t{key[0]}_{key[1]}_{key[2]}_rs")
        except Exception as e: v = dict(tid=key[0], arm=key[1], gap=r["gap"], solved=False, gap_composable=False, why=f"scorer exception {e!r}"[:300], scorer_error=True)
        v.update(k=key[2], phase=c["phase"], cost=c.get("cost"), rescored=True, v1_solved=v0["solved"], v1_composable=v0.get("gap_composable"))
        W("verdicts_rescored.jsonl", v)
        print(f"  RESCORED t{key[0]} {key[1]}{key[2]} ({c['phase']}): v1 solved={v0['solved']} -> solved={v['solved']} original_rule_pass={v.get('original_rule_pass')} "
              f"composable {v0.get('gap_composable')} -> {v.get('gap_composable')} {[(x.get('route'), x.get('cls')) for x in v.get('runs', [])]}", flush=True)
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, rows))
    R2 = list(jl(out_p)); ch = [v for v in R2 if v["solved"] != v["v1_solved"] or v.get("gap_composable") != v.get("v1_composable")]
    print(f"re-scored {len(R2)} pre-fix verdicts; changed: {[(v['tid'], v['arm'], v['k'], v['v1_solved'], v['solved']) for v in ch] or 'none'}", flush=True)


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "report"
    {"freeze": freeze, "control": control, "lock": lock_prompts, "report": report, "v2": apply_v2, "rescore": rescore}.get(m, lambda: run(sys.argv[2]))() if m != "run" else run(sys.argv[2])
