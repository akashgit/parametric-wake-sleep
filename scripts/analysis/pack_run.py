"""Run the independent review's single-gap named-helper audit pack (1 Jan 2027 ~23:20; Lean only, no model calls).
Each file (written by the review, independent-review/transition-pilot/coordination/pack01/) is a whole Lean file on the true prefix with the
unchanged theorem: the board's verified helpers with proofs, the one open lemma ('gap') proved by `first | exact helper | apply helper ... |
fail "NAMED_MISS"`, the theorem's assembly, `#print axioms` for every name and `#print` of the gap. Each is compiled standalone with our
normal check settings (lake env lean -M 16000 -j 2, 1,180 s). Classes:
  WIN            the whole file is clean (exit 0, no error, no sorry warning), every printed name uses standard axioms only, and the strict
                 re-check passes (no banned token after the prefix; the prefix is the real file prefix; the theorem's statement is unchanged)
  NAMED_MISS     every branch failed (the NAMED_MISS error at the gap) and the context before the gap is clean
  CONTEXT_ERROR  an error before the gap (the helpers or prefix do not compile here)
  TIMEOUT        the run was killed for time or memory, or a heartbeat timeout stopped the gap's branches
  GAP_ERROR      another error inside the gap; ROOT_ERROR the gap is clean but the theorem's assembly (or a later part) fails
  STRICT_FAIL    clean, but the strict re-check fails; AXIOMS clean, but a name is missing from #print axioms or uses a non-standard axiom
    LEAN_REMOTE=host BP_SLOTS=40 python3 scripts/analysis/pack_run.py PACK_DIR
  -> PACK_DIR/results.jsonl (one row per id, incl. same_as rows copied from their original), PACK_DIR/summary.txt
  --proj  the same files under the grh project's own lakefile options (what `lake build` passes: -DautoImplicit=false
          -DrelaxedAutoImplicit=false -DmaxSynthPendingDepth=3 -Dpp.unicode.fun=true -DmaxHeartbeats=4000000 --tstack=400000); our
          checkers and the first pass run plain `lake env lean` (core defaults: 200,000 heartbeats, maxSynthPendingDepth 1, autoImplicit on).
          -> PACK_DIR/results_project_options.jsonl, PACK_DIR/summary_project_options.txt
  --split  the files that timed out in BOTH passes, one variant per branch of the gap's `first` (the same file with only that branch
          kept before `fail "NAMED_MISS"`; a heartbeat timeout is not caught by `first`, so the branches after it never ran), plain settings.
          -> PACK_DIR/results_timeout_split.jsonl (one row per branch, classified as above), PACK_DIR/summary_timeout_split.txt"""
import collections, concurrent.futures as cf, json, os, re, sys, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
PACK = os.path.abspath(sys.argv[1]); PROJ = "--proj" in sys.argv
OUT = os.path.join(PACK, "results_project_options.jsonl" if PROJ else "results.jsonl")
POPT = "-DautoImplicit=false -DrelaxedAutoImplicit=false -DmaxSynthPendingDepth=3 -Dpp.unicode.fun=true -DmaxHeartbeats=4000000 --tstack=400000"; STD = {"propext", "Classical.choice", "Quot.sound"}
sys.path.insert(0, os.path.join(B.ROOT, "scripts/analysis")); _a = sys.argv; sys.argv = ["fps.py", "e1", "A"]; import fps as F; sys.argv = _a
ITEMS = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}


def truth(tid):
    """(true file prefix up to the theorem, true statement) from the grh source (fixed 1 Jan after the review's note: definitive38
    rows carry no statement)."""
    tk = F.tinfo(ITEMS[int(tid)])[2]
    orig = open(os.path.join(F.B.GRH_LOCAL, tk["file"])).read(); assert orig.count(tk["stmt"]) == 1
    return orig.split(tk["stmt"])[0].rstrip(), tk["stmt"]


def classify(m, src, rc, out, wall):
    errs = [(int(e.group(1)), e.group(0)) for e in re.finditer(r":(\d+):\d+: error[^\n]*", out)]
    sor = [int(q.group(1)) for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out)]
    gs, ge = int(m["gap_start"]), int(m["gap_end"])
    ax = {}
    for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out):
        ax[n_.split(".")[-1]] = {a.strip() for a in (a_ or "").split(",") if a.strip()}
    killed = out in ("error: timeout",) or out.startswith("error: ssh") or "excessive time" in out or rc == 137 or \
        re.search(r"memory_exception|excessive memory|out of memory", out)
    before = [e for l, e in errs if l < gs]; inside = [e for l, e in errs if gs <= l <= ge]; after = [e for l, e in errs if l > ge]
    info = dict(errors_before=len(before), errors_gap=len(inside), errors_after=len(after), sorry_warnings=len(sor),
                first_error=(errs[0][1][:300] if errs else ""), axioms={k: sorted(v) for k, v in ax.items()})
    if killed and not errs: return "TIMEOUT", info
    if before: return "CONTEXT_ERROR", info
    if inside:
        if any("heartbeats" in e or "timeout" in e for e in inside) and not any("NAMED_MISS" in e for e in inside): return "TIMEOUT", info
        if any("NAMED_MISS" in e for e in inside): return "NAMED_MISS", info
        return "GAP_ERROR", info
    if killed: return "TIMEOUT", info
    if after or rc != 0 or sor: return "ROOT_ERROR", info
    names = list(dict.fromkeys(list(m["names"]) + [m["root"], m["gap"]]))
    bad = [n for n in names if n.split(".")[-1] not in ax or ax[n.split(".")[-1]] - STD]
    info["nonstandard_or_missing_axioms"] = bad
    strict = []
    head, stmt = truth(m["tid"])
    if not src.startswith(head): strict.append("file does not start with the true prefix")
    if src.count(stmt) != 1: strict.append(f"true statement occurs {src.count(stmt)} times")
    if B.S.BANNED.search(B.S.strip_comments(src[len(head):])): strict.append("banned token after the prefix")
    info["strict"] = strict
    if strict: return "STRICT_FAIL", info
    if bad: return "AXIOMS", info
    return "WIN", info


def lean_proj(src):
    """B.lean with the project's lakefile options (same slot pool, memory cap, watchdog and 1,180 s limit)."""
    with B.slot() as i:
        for attempt in range(6):
            t0 = time.time()
            try:
                r = B._remote(i, f'cd {B.S.RBASE}/grh && f=$(mktemp /tmp/bpXXXXXX.lean) && cat > $f && timeout -s KILL 1180 lake env lean {POPT} -M {B.LEAN_MEM} -j {B.LEAN_J} $f; rc=$?; [ -f $f.memkill ] && echo "excessive memory (watchdog killed this check)"; rm -f $f $f.memkill; exit $rc', 1200, src.encode())
                out = (r.stdout + r.stderr).decode(errors="replace"); rc = r.returncode
                if rc == 255 and attempt < 5 and not re.search(r":\d+:\d+: (error|warning)", out): time.sleep(20 * (attempt + 1)); continue
                if rc == 137 and time.time() - t0 > 1150: out += "\nexcessive time (remote timeout, 1180 s)"
                if rc == 0 and B.CRASH.search(out): rc = 99
                return rc, out
            except B.subprocess.TimeoutExpired: return 1, "error: timeout"
            except Exception as e: err = str(e); time.sleep(10)
        return 1, f"error: ssh {err}"


def one(m):
    src = open(os.path.join(PACK, m["path"])).read()
    t0 = time.time(); rc, out = lean_proj(src) if PROJ else B.lean(src); wall = round(time.time() - t0, 1)
    cls, info = classify(m, src, rc, out, wall)
    return dict(id=m["id"], family=m["family"], tid=m["tid"], gap=m["gap"], cls=cls, exit_code=rc, wall_s=wall, **info, stdout=out)


def split():
    M = {m["id"]: m for m in (json.loads(l) for l in open(os.path.join(PACK, "manifest.jsonl")))}
    R1 = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(PACK, "results.jsonl"))}
    R2 = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(PACK, "results_project_options.jsonl"))}
    ids = sorted(k for k in M if not M[k].get("same_as") and R1[k]["cls"] == "TIMEOUT" and R2[k]["cls"] == "TIMEOUT")
    out = os.path.join(PACK, "results_timeout_split.jsonl"); done = {(json.loads(l)["id"], json.loads(l)["branch"]) for l in open(out)} if os.path.exists(out) else set()
    jobs = []
    for k in ids:
        m = M[k]; L = open(os.path.join(PACK, m["path"])).read().split("\n"); gs, ge = int(m["gap_start"]), int(m["gap_end"])
        f0 = next(i for i in range(gs - 1, ge) if L[i].strip() == "first")
        fl = next(i for i in range(f0, ge) if L[i].strip().startswith('| fail "NAMED_MISS"'))
        br = list(range(f0 + 1, fl))
        for j, bi in enumerate(br):
            if (k, j) in done: continue
            V = L[:f0 + 1] + [L[bi]] + L[fl:]
            mv = dict(m, gap_end=ge - (len(br) - 1)); jobs.append((k, j, L[bi].strip()[2:], mv, "\n".join(V)))
    print(f"{len(ids)} files timed out in both passes; {len(jobs)} branch variants to run", flush=True)
    def run1(job):
        k, j, b, mv, src = job; t0 = time.time(); rc, o = B.lean(src); w = round(time.time() - t0, 1)
        cls, info = classify(mv, src, rc, o, w)
        return dict(id=k, branch=j, tactic=b, cls=cls, exit_code=rc, wall_s=w, **info, stdout=o if cls == "WIN" else o[-3000:])
    with cf.ThreadPoolExecutor(int(os.environ.get("BP_SLOTS", 36))) as ex:
        for r in ex.map(run1, jobs):
            with open(out, "a") as f: f.write(json.dumps(r) + "\n")
            print(f"{r['id']:16s} #{r['branch']:2d} {r['cls']:12s} {r['wall_s']:6.1f}s {r['tactic'][:70]}", flush=True)
    S = [json.loads(l) for l in open(out)]
    per = collections.defaultdict(collections.Counter)
    for r in S: per[r["id"]][r["cls"]] += 1
    wins = sorted({(r["id"], r["tactic"]) for r in S if r["cls"] == "WIN"})
    txt = (f"timeout split: {len(ids)} files that timed out under both settings, {len(S)} branch variants (plain settings, {B.S.REMOTE}), "
           f"{time.strftime('%Y-%m-%d %H:%M')}\nclasses over branches: {dict(collections.Counter(r['cls'] for r in S))}\n"
           f"per file: " + "; ".join(f"{k}: {dict(v)}" for k, v in sorted(per.items())) + f"\nWIN branches: {wins}\n")
    open(os.path.join(PACK, "summary_timeout_split.txt"), "w").write(txt); print(txt, flush=True)


def main():
    M = [json.loads(l) for l in open(os.path.join(PACK, "manifest.jsonl"))]
    done = {json.loads(l)["id"] for l in open(OUT)} if os.path.exists(OUT) else set()
    todo = [m for m in M if not m.get("same_as") and m["id"] not in done]
    print(f"{len(M)} rows, {sum(1 for m in M if not m.get('same_as'))} unique, {len(todo)} to run on {B.S.REMOTE}", flush=True)
    with cf.ThreadPoolExecutor(int(os.environ.get("BP_SLOTS", 40))) as ex:
        for r in ex.map(one, todo):
            with open(OUT, "a") as f: f.write(json.dumps(r) + "\n")
            print(f"{r['id']:28s} {r['cls']:13s} rc={r['exit_code']} {r['wall_s']:7.1f}s {r['first_error'][:100]}", flush=True)
    R = {json.loads(l)["id"]: json.loads(l) for l in open(OUT)}
    for m in M:                                   # duplicates: same file content as an earlier row
        if m.get("same_as") and m["id"] not in R and m["same_as"] in R:
            r = dict(R[m["same_as"]], id=m["id"], family=m["family"], tid=m["tid"], gap=m["gap"], same_as=m["same_as"])
            with open(OUT, "a") as f: f.write(json.dumps(r) + "\n")
            R[m["id"]] = r
    c = collections.Counter(r["cls"] for k, r in R.items() if not r.get("same_as"))
    byf = collections.defaultdict(collections.Counter)
    for k, r in R.items():
        if not r.get("same_as"): byf[r["family"]][r["cls"]] += 1
    wins = sorted(k for k, r in R.items() if r["cls"] == "WIN" and not r.get("same_as"))
    walls = sorted(r["wall_s"] for r in R.values() if not r.get("same_as"))
    txt = (f"pack {os.path.basename(PACK)}: {len(M)} manifest rows, {len(walls)} unique files run on {B.S.REMOTE} (lake env lean {POPT + ' ' if PROJ else ''}-M {B.LEAN_MEM} -j {B.LEAN_J}, "
           f"1,180 s limit), {time.strftime('%Y-%m-%d %H:%M')}\nclasses (unique files): {dict(c)}\nby family: " +
           "; ".join(f"{f}: {dict(v)}" for f, v in sorted(byf.items())) + f"\nWIN ids: {wins}\nwall time s: median {walls[len(walls) // 2] if walls else 0}, max {walls[-1] if walls else 0}\n"
           "same_as rows carry their original's result (marked same_as).\n")
    if PROJ: txt = "UNDER THE PROJECT'S LAKEFILE OPTIONS (" + POPT + ")\n" + txt
    open(os.path.join(PACK, "summary_project_options.txt" if PROJ else "summary.txt"), "w").write(txt); print(txt, flush=True)


if __name__ == "__main__":
    split() if "--split" in sys.argv else main()
