"""Compression runs on an RH subtree task.

    python rhrun.py TASKDIR RUNNAME full   [--budget 30]
    python rhrun.py TASKDIR RUNNAME c0     [--budget 6]     # file-at-a-time, no memory
    python rhrun.py TASKDIR RUNNAME text   [--budget 6]     # file-at-a-time + a carried text library (library.md)

The agent never sees the rest of the proof except as listed: in chunked modes, one file plus the statements (no proofs)
of the subtree files it imports, and (text mode) the library it has written so far.
"""
import json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import subtree as S
from flatten import blocks, split_decl

RCX = """#!/bin/sh
# rcx check : copy this workspace's files into the build sandbox, build the subtree, verify and score.
set -eu
. ./.rcx
mkdir -p .checks; n=$(ls .checks | wc -l | tr -d " ")
[ "${1:-}" = check ] || { echo "usage: rcx check"; exit 1; }
[ "$n" -lt "$BUDGET" ] || { echo "check budget exhausted ($n/$BUDGET)"; exit 1; }
d=.checks/$(printf %03d $n); mkdir -p $d
python3 "$HERE/rhrun.py" --assemble "$STATE" "$PWD/src" "$d/cand"
python3 "$HERE/subtree.py" check "$TASK" "$SANDBOX" "$d/cand" --json $EXTRA > $d/result.json || true
python3 -c "import json;r=json.load(open('$d/result.json'));print('OK' if r['ok'] else 'REJECTED','| subtree size',r.get('size_cand'));print('' if r['ok'] else r['problems'][:12]);print(r.get('errors','')[-5000:])"
echo "[checks used: $((n+1))/$BUDGET]"
"""

BRIEF_FULL = """# Task: compress a part of a large Lean 4 proof

`src/` contains {nfiles} Lean files: one subtree of a very large Lean 4 + Mathlib development. Everything compiles. Your job: rewrite these files so they are **as short as possible** while the development still builds.

## Rules (enforced by the checker)
- **Fixed declarations:** listed in `fixed.json`, per file. All definitions/instances/structures must stay **verbatim**. The listed theorems are used elsewhere in the development, so their **name, statement and attributes** must stay the same, **in the same file**.
- **Free:** all other theorems/lemmas (internal helpers). You may delete, merge, generalize, reorder or move them between these files, and you may add new helper theorems.
- **Imports:** only modules these files already import, or modules of this subtree.
- **Banned:** `sorry`, `admit`, `native_decide`, `axiom`, `implemented_by`.
- **Score:** total non-whitespace characters outside comments, over all files.

## Tool
```
rcx check     # copy src/ into the build sandbox, build the subtree, verify, score. Budget: {budget} checks (each takes ~0.5-3 min).
```
You can only read files in this directory. Use your Lean/Mathlib knowledge and the compiler's feedback.

## Deliverables
- Your best version left in `src/` (it must have passed `rcx check`; if your last edits broke it, restore the last passing version).
- `notes.md`: the kinds of redundancy you found and how you removed them.
"""

BRIEF_CHUNK = """# Task: compress ONE file of a large Lean 4 proof

`src/{rel}` is one file of a very large Lean 4 + Mathlib development, which you see **one file at a time**. `context.lean` lists the statements (proofs omitted) of the files of this part of the development that `src/{rel}` imports. Make `src/{rel}` **as short as possible** while everything still builds.

## Rules (enforced)
- **Fixed declarations:** listed in `fixed.json` (definitions verbatim; theorems with the same name, statement and attributes) because other files use them. Everything else in the file is free: delete, merge or rewrite, and add helper theorems.
- **Imports:** only modules the subtree already imports.
- **Banned:** `sorry`, `admit`, `native_decide`, `axiom`.
- **Score:** non-whitespace characters.
{memory}
## Tool
```
rcx check     # build with your version of the file, verify, score. Budget: {budget} checks.
```
Leave your best passing version in `src/{rel}`. If nothing passes, restore the original (`orig.lean`).
"""

TOOLS = {"grep": """
## Codebase search (text)
```
lib search QUERY    # search the WHOLE development (not just this part): regex over lemma names, then keyword match on statements
```
Returns up to 15 lemmas you can use here (already imported), with exact statements. The development is far larger than what you see; a
shorter proof often exists via a lemma proved elsewhere. Search is free (does not use checks).
""", "ask": """
## Parametric memory
```
mem ask "GOAL"      # ask a model that has been trained on this whole development (and on compressed proofs of earlier files)
```
Give it a goal statement (Lean syntax); it suggests up to 15 existing lemmas that are usable here, with exact statements. It is a
small model: suggestions can be wrong, so check them. Asking is free (does not use checks).
"""}

if os.environ.get("MEM_PROTO") == "recall":   # H5 proper: the Opus-designed usage memory from Exp E
    TOOLS["ask"] = """
## Parametric memory
```
mem ask "GOAL"      # recall which existing lemmas proofs of goals like this one actually USE
```
A model trained on ~11k (goal, lemmas-its-proof-used) pairs from this whole development. Give it a goal statement (Lean syntax; a
subgoal from inside a proof works too); it returns up to 15 lemmas usable here, with exact statements. Unlike keyword search it knows
*usage*: on held-out goals it finds ~56% of the lemmas a proof needs in its top 10 (keyword search: ~40%), especially lemmas from
other files whose statements look unrelated. It can be wrong, so check suggestions. Asking is free (does not use checks).
"""

LIBCAP_NOTE = """**`library.md` is capped at {cap} characters** (it is currently near or below that). Anything beyond the cap is cut off and lost. When your additions would exceed it, rewrite the whole file: condense, merge and drop the least useful notes, so the most valuable knowledge survives.
"""

MEMORY = """
## Your library (memory across files)
`library.md` holds notes that **you** wrote while compressing earlier files of this development: useful lemmas (with their file and exact statement), recurring proof patterns, and tactics that worked or failed. Read it first. Before finishing, **append** what will help with later files (keep it concise; it is all you will remember).
"""


RAG_NOTE = """**`library.md` shows only the notes most relevant to this file** ({shown} of {total} characters, at most {cap}), selected automatically (BM25 against this file) from your full notes archive. Append your new notes at the end as usual: everything you append is added to the archive, which keeps all notes.
"""
LIBCAP = int(sys.argv[sys.argv.index("--libcap") + 1]) if "--libcap" in sys.argv else 0
LIBRAG = int(sys.argv[sys.argv.index("--librag") + 1]) if "--librag" in sys.argv else 0   # text retrieval over an uncapped archive


def sections(lib):
    """library.md split at '## ' headers (the first chunk is the '# Library' title)."""
    parts = re.split(r"(?m)^(?=## )", lib)
    return [x for x in parts if x.strip() and not re.fullmatch(r"\s*# Library\s*", x)]


def rag(lib, query, cap):
    """BM25 (k1 1.2, b 0.75) over the archive's sections against the file's identifiers; best sections up to cap chars, shown in
    archive order. Returns (text, n_chars)."""
    import math
    tok = lambda t: [w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_']{2,}", t.replace(".", " "))]
    secs = sections(lib)
    if sum(len(x) for x in secs) <= cap: return "# Library\n" + "".join(secs), sum(len(x) for x in secs)
    docs = [tok(x) for x in secs]; N = len(docs); avg = sum(map(len, docs)) / N; df = {}
    for d in docs:
        for w in set(d): df[w] = df.get(w, 0) + 1
    q = set(tok(query)); score = []
    for i, d in enumerate(docs):
        tf = {}
        for w in d: tf[w] = tf.get(w, 0) + 1
        score.append(sum(math.log(1 + (N - df[w] + .5) / (df[w] + .5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (.25 + .75 * len(d) / avg)) for w in q if w in tf))
    keep, used = set(), 0
    for i in sorted(range(N), key=lambda i: -score[i]):
        if used + len(secs[i]) <= cap: keep.add(i); used += len(secs[i])
    return "# Library\n" + "".join(secs[i] for i in sorted(keep)), used
SKILL = (lambda v: (v[0], v[1], int(v[2])))(sys.argv[sys.argv.index("--skill") + 1].split(",")) if "--skill" in sys.argv else None   # URL,MODEL,ROUNDS
SLEEP_EVERY = int(sys.argv[sys.argv.index("--sleep-every") + 1]) if "--sleep-every" in sys.argv else 0


def online_sleep(run, tname, cyc):
    if os.path.exists(f"/tmp/pc/online/{run}/c{cyc}/done.json"): return
    port = SKILL[0].rsplit(":", 1)[1].split("/")[0]
    subprocess.run([sys.executable, f"{HERE}/online_sleep.py", run, tname, str(cyc), "--port", port, "--name", SKILL[1], "--gpu", os.environ.get("SKILL_GPU", "0")], check=False)


TOOLCFG = dict(index="/tmp/pc/recog/index.json", mem_url=os.environ.get("MEM_URL", "http://localhost:8102/v1"), mem_model=os.environ.get("MEM_MODEL", "mem"), mem_proto=os.environ.get("MEM_PROTO", "chat"))


def closure(rel):
    """grh files transitively imported by rel (plus rel itself): lemmas usable without new imports."""
    allm = S.mods(); seen, todo = set(), [rel[:-5].replace("/", ".")]
    while todo:
        m = todo.pop()
        if m in seen or m not in allm: continue
        seen.add(m); todo += S.imports(open(f"{S.GRH}/src/{allm[m]}").read())
    return sorted(allm[m] for m in seen)


def topo(taskdir):
    meta = json.load(open(f"{taskdir}/meta.json")); mods = meta["modules"]; rel = {m: m.replace(".", "/") + ".lean" for m in mods}
    deps = {m: [i for i in S.imports(open(f"{taskdir}/orig/{rel[m]}").read()) if i in mods] for m in mods}
    order, seen = [], set()
    def visit(m):
        if m in seen: return
        seen.add(m)
        for d in deps[m]: visit(d)
        order.append(m)
    for m in sorted(mods): visit(m)
    return [rel[m] for m in order], deps, rel


def statements_view(text):
    out = []
    for b in blocks(text):
        sd = split_decl(b)
        if sd: out.append(sd[0] + sd[1].rstrip() + " := …")
        elif not re.match(r"\s*(/-!|--)", b): out.append(b.rstrip())
    return "\n".join(out)


def assemble(state, src, dst):
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(state, dst)
    for r, _, fs in os.walk(src):
        for f in fs:
            p = os.path.join(r, f); q = os.path.join(dst, os.path.relpath(p, src)); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy(p, q)


def claude(ws, brief, log):
    env = dict(os.environ, PATH=f"{ws}:" + os.environ["PATH"])
    if os.path.exists(log):  # keep aborted transcript on resume
        k = 1
        while os.path.exists(f"{log}.aborted{k}"): k += 1
        os.rename(log, f"{log}.aborted{k}")
    with open(log, "w") as tf:
        subprocess.run(["claude", "-p", brief, "--model", "opus", "--output-format", "stream-json", "--verbose",
                        "--allowedTools", "Bash(rcx:*)", "Bash(./rcx:*)", "Bash(lib:*)", "Bash(./lib:*)", "Bash(mem:*)", "Bash(./mem:*)", "Read(./**)", "Write(./**)", "Edit(./**)", "Bash(ls:*)",
                        "--disallowedTools", "Read(//Users/**/frontier-math/**)", "Read(../**)", "Bash(cat:*)", "Bash(find:*)", "Bash(grep:*)", "WebSearch", "WebFetch"],
                       cwd=ws, env=env, stdout=tf, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=4 * 3600)


def sandbox(name):
    sb = f"/tmp/pc/sb-{name}"
    if S.REMOTE: os.makedirs(sb, exist_ok=True)   # remote Lean: the sandbox lives on the remote host (subtree.rsb)
    elif not os.path.exists(f"{sb}/lakefile.toml"): shutil.rmtree(sb, ignore_errors=True); subprocess.run(["cp", "-cR", S.GRH, sb], check=True)
    return sb


def main():
    if sys.argv[1] == "--assemble": assemble(*sys.argv[2:5]); return
    taskdir, run, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    budget = int(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else (30 if mode == "full" else 6)
    meta = json.load(open(f"{taskdir}/meta.json")); tname = os.path.basename(taskdir.rstrip("/"))
    runl = os.path.join(HERE, "..", "..", "runs", "proofcomp_rh", run, tname); os.makedirs(runl, exist_ok=True)
    root = os.path.expanduser(f"~/agent-ws/rh-{run}-{tname}"); os.makedirs(root, exist_ok=True)
    state = f"{root}/state"
    if not os.path.exists(state): shutil.copytree(sys.argv[sys.argv.index("--state-from") + 1] if "--state-from" in sys.argv else f"{taskdir}/orig", state)
    tools = sys.argv[sys.argv.index("--tools") + 1].split(",") if "--tools" in sys.argv else []
    sb = sandbox(f"{run}-{tname}")
    if mode == "full":
        ws = f"{root}/ws"; os.makedirs(ws, exist_ok=True)
        if not os.path.exists(f"{ws}/src"): shutil.copytree(state, f"{ws}/src")
        json.dump(meta["targets"], open(f"{ws}/fixed.json", "w"), indent=1)
        open(f"{ws}/.rcx", "w").write(f"STATE={state}\nTASK={taskdir}\nSANDBOX={sb}\nHERE={HERE}\nBUDGET={budget}\nEXTRA=\n")
        open(f"{ws}/rcx", "w").write(RCX); os.chmod(f"{ws}/rcx", 0o755)
        claude(ws, BRIEF_FULL.format(nfiles=len(meta["files"]), budget=budget), f"{runl}/transcript.jsonl")
        r = S.check(taskdir, sb, f"{ws}/src"); final = f"{ws}/src"
    else:
        order, deps, rel = topo(taskdir); iu = json.load(open(f"{taskdir}/internal_uses.json")); lib = f"{root}/library.md"
        if mode == "text" and not os.path.exists(lib): open(lib, "w").write("# Library\n")
        cj = f"{runl}/chunks.json"; log = json.load(open(cj)) if os.path.exists(cj) else []  # resume-safe
        if SLEEP_EVERY: online_sleep(run, tname, 1)   # seed cycle (Bessel edits only), skipped if done
        for f in order:
            ws = f"{root}/chunk_{f.replace('/', '_')[:-5]}"
            if os.path.exists(f"{ws}/done"): continue
            if "--files" in sys.argv and f.split("/")[-1] not in sys.argv[sys.argv.index("--files") + 1].split(","): continue
            os.makedirs(f"{ws}/src/" + os.path.dirname(f), exist_ok=True)
            shutil.copy(f"{state}/{f}", f"{ws}/src/{f}"); shutil.copy(f"{state}/{f}", f"{ws}/orig.lean")
            m = f[:-5].replace("/", ".")
            ctx = "\n\n".join(f"-- ===== {d} =====\n" + statements_view(open(f"{state}/{rel[d]}").read()) for d in deps[m])
            open(f"{ws}/context.lean", "w").write(ctx or "-- (no imports from this part of the development)")
            fixed = {f: sorted(set(meta["targets"][f]) | set(iu[f]))}; json.dump(fixed, open(f"{ws}/fixed.json", "w"), indent=1)
            json.dump(fixed, open(f"{ws}/extra.json", "w"))
            if mode == "text" and LIBRAG:
                shown, nshown = rag(open(lib).read(), open(f"{state}/{f}").read(), LIBRAG); open(f"{ws}/library.md", "w").write(shown)
            elif mode == "text": shutil.copy(lib, f"{ws}/library.md")
            open(f"{ws}/.rcx", "w").write(f"STATE={state}\nTASK={taskdir}\nSANDBOX={sb}\nHERE={HERE}\nBUDGET={budget}\nEXTRA='--extra {ws}/extra.json'\n")
            open(f"{ws}/rcx", "w").write(RCX.replace("$EXTRA", "--extra $XTRA").replace(". ./.rcx", ". ./.rcx; XTRA=" + f"{ws}/extra.json")); os.chmod(f"{ws}/rcx", 0o755)
            if tools:
                json.dump(dict(index=TOOLCFG["index"], closure=closure(f), mem_url=TOOLCFG["mem_url"], mem_model=TOOLCFG["mem_model"], mem_proto=TOOLCFG["mem_proto"], file=f), open(f"{ws}/.tools.json", "w"))
                for t, sub in [x for x in (("lib", "search"), ("mem", "ask")) if {"lib": "grep", "mem": "ask"}[x[0]] in tools]:
                    open(f"{ws}/{t}", "w").write(f'#!/bin/sh\ncd "$(dirname "$0")" && exec python3 {HERE}/libtool.py {sub} "$@"\n'); os.chmod(f"{ws}/{t}", 0o755)
            s0 = S.size(open(f"{state}/{f}").read())
            if os.path.isdir(f"{ws}/.checks") and os.listdir(f"{ws}/.checks"):   # resumed chunk: a killed session's checks must not eat this session's budget
                k = 1
                while os.path.exists(f"{ws}/.checks.aborted{k}"): k += 1
                os.rename(f"{ws}/.checks", f"{ws}/.checks.aborted{k}")
            for _try in range(2):  # retry once if the session died without doing anything (e.g. 128k output-token cap)
                claude(ws, BRIEF_CHUNK.format(rel=f, budget=budget, memory=((MEMORY + (LIBCAP_NOTE.format(cap=LIBCAP) if LIBCAP else "") + (RAG_NOTE.format(shown=nshown, total=len(open(lib).read()), cap=LIBRAG) if LIBRAG else "")) if mode == "text" else "") + "".join(TOOLS[t] for t in tools)), f"{runl}/chunk_{f.replace('/', '_')[:-5]}.jsonl")
                if os.path.isdir(f"{ws}/.checks") and os.listdir(f"{ws}/.checks"): break
                if S.size(open(f"{ws}/src/{f}").read()) != s0: break
            cand = f"{root}/tmpcand"; assemble(state, f"{ws}/src", cand)
            r = S.check(taskdir, sb, cand, extra=f"{ws}/extra.json"); s1 = S.size(open(f"{ws}/src/{f}").read()); acc = r["ok"] and s1 < s0
            if acc:
                shutil.copy(f"{ws}/src/{f}", f"{state}/{f}")
                os.makedirs(os.path.dirname(f"{root}/opus/{f}"), exist_ok=True); shutil.copy(f"{ws}/src/{f}", f"{root}/opus/{f}")   # Opus's own version (sleep data)
            if mode == "text" and LIBRAG and os.path.exists(f"{ws}/library.md"):   # archive += every section Opus added or changed
                old = set(sections(shown)); new = [x for x in sections(open(f"{ws}/library.md").read()) if x not in old]
                A = open(lib).read(); open(lib, "w").write(A + ("" if A.endswith("\n") else "\n") + "".join(new))
            elif mode == "text" and os.path.exists(f"{ws}/library.md"):
                L = open(f"{ws}/library.md").read()
                if LIBCAP and len(L) > LIBCAP: L = L[:LIBCAP] + "\n[library truncated at the cap]\n"   # hard cap: overflow is lost
                open(lib, "w").write(L)
            rec = dict(file=f, size0=s0, size1=s1 if acc else s0, accepted=acc, problems=r["problems"][:3])
            if mode == "text": rec["lib_chars"] = len(open(lib).read())
            if LIBRAG: rec["rag_shown"] = nshown
            if SKILL and acc:   # skills-memory post-pass: the slept prover rewrites proofs in Opus's accepted file (Lean-verified), then re-check
                import dream as D
                D.MODE = "shorten"; url, model, rounds = SKILL
                bak = open(f"{state}/{f}").read(); sk0 = S.size(bak)
                with open(f"{runl}/skill_{f.replace('/', '_')[:-5]}.jsonl", "w") as lg:
                    for _ in range(rounds):
                        txt, saved = D.dream_file(f"{state}/{f}", sb, url, model, 4, 40, lg); open(f"{state}/{f}", "w").write(txt)
                        if saved == 0: break
                r2 = S.check(taskdir, sb, state, extra=f"{ws}/extra.json")
                if not r2["ok"]: open(f"{state}/{f}", "w").write(bak)
                rec.update(size_opus=sk0, size1=S.size(open(f"{state}/{f}").read()), skill_ok=r2["ok"])
            log.append(rec); print(log[-1], flush=True)
            if SLEEP_EVERY and acc and sum(x["accepted"] for x in log) % SLEEP_EVERY == 0: online_sleep(run, tname, sum(x["accepted"] for x in log) // SLEEP_EVERY + 1)
            json.dump(log, open(f"{runl}/chunks.json", "w"), indent=1); open(f"{ws}/done", "w").write("")
        r = S.check(taskdir, sb, state); final = state
        if mode == "text": shutil.copy(lib, f"{runl}/library.md")
    out = {k: v for k, v in r.items() if k != "errors"}; json.dump(out, open(f"{runl}/score.json", "w"))
    shutil.make_archive(f"{runl}/final_src", "gztar", final); print(tname, mode, out)


if __name__ == "__main__":
    main()
