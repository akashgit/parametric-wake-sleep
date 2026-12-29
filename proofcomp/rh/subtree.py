"""Library-bound compression tasks on the RH proof (Sernau et al.'s readable edition, `lsernau/grh-lean/grh`).

A task is a subtree S of modules (a module-name prefix). The candidate rewrites the files of S. Fixed (targets):
  * every non-theorem declaration of S (def/abbrev/instance/structure/class/inductive/...), VERBATIM
    (definitional unfolding outside S depends on bodies);
  * every theorem/lemma of S that is used outside S (name occurs in a non-S file), or carries an attribute;
    their statements and attributes must be unchanged, in the same file.
Everything else (S-internal lemmas, proofs) is free. Imports may only use modules imported by S originally or modules of S.

    python subtree.py make PREFIX TASKDIR             # build a task
    python subtree.py check TASKDIR SANDBOX CANDDIR    # verify + score (CANDDIR mirrors the S files, relative to src/)
"""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flatten import blocks, split_decl, strip_comments, HDR

GRH = os.path.expanduser("~/frontier-math/proofcomp/rh/grh-lean/grh")
LAKE = os.path.expanduser("~/.elan/bin/lake")
NONTHM = re.compile(r"^(?:/--.*?-/\s*)?(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|nonrec|partial|unsafe|public)\s+)*"
                    r"(def|abbrev|instance|structure|class|inductive|opaque|axiom|macro|syntax|notation|elab|irreducible_def)\b", re.S)
BANNED = re.compile(r"\b(sorry|admit|native_decide|implemented_by|extern|ofReduceBool)\b|^\s*axiom\b", re.M)


import contextlib, fcntl, time as _time


# Remote Lean: when LEAN_REMOTE (env) or the durable switch file names a host (e.g. wsp.minic, set up by scripts/wsp_lean_setup.sh),
# every Lean build/compile runs there, in /scratch/lean/sb/<basename of the local sandbox path>; the Mac only ships files.
_SW = os.path.expanduser("~/frontier-math/wake-sleep-state/lean_remote")
REMOTE = os.environ.get("LEAN_REMOTE", open(_SW).read().strip() if os.path.exists(_SW) else "")
RBASE = "/scratch/lean"
SSH = ["ssh", "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/pc/ssh-%C", "-o", "ControlPersist=3600", "-o", "ServerAliveInterval=30"]
RENV = "ulimit -n 65536; export PATH=$HOME/.elan/bin:$PATH; "
if os.environ.get("LEAN_THREADS"): RENV += f"export LEAN_NUM_THREADS={int(os.environ['LEAN_THREADS'])}; "   # cap Lean worker threads per check (default: all cores)


def rsb(sandbox):
    """Remote sandbox for a local sandbox path; created on first use: own src + own copy of the base build, packages shared."""
    sb = f"{RBASE}/sb/{os.path.basename(sandbox.rstrip('/'))}"
    init = (f"test -f {sb}/.ready || flock {sb}.lock sh -c 'test -f {sb}/.ready || (rm -rf {sb} && mkdir -p {sb}/.lake && "
            f"cp -a {RBASE}/grh/src {RBASE}/grh/lakefile.toml {RBASE}/grh/lake-manifest.json {RBASE}/grh/lean-toolchain {sb}/ && "
            f"cp -a {RBASE}/grh/.lake/build {sb}/.lake/ && ln -s {RBASE}/grh/.lake/packages {sb}/.lake/packages && touch {sb}/.ready)'; ")
    return sb, init


def remote(cmd, timeout, stdin=None):
    return subprocess.run(SSH + [REMOTE, RENV + cmd], input=stdin, capture_output=True, timeout=timeout)


@contextlib.contextmanager
def lean_slot(n=3):
    """Global semaphore across processes: at most n concurrent Lean builds/compiles (the Mac runs out of system file handles otherwise).
    Remote Lean has its own, wider pool (wsp: 160 cores)."""
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    pre, n = ("rlean", 16) if REMOTE else ("lean", n)
    while True:
        for i in range(n):
            f = open(f"/tmp/pc/locks/{pre}{i}", "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: f.close(); continue
            try: yield
            finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
            return
        _time.sleep(2)


def size(t):
    return len(re.sub(r"\s", "", strip_comments(t)))


def mods(prefix=None):
    out = {}
    for r, _, fs in os.walk(f"{GRH}/src"):
        for f in fs:
            if f.endswith(".lean"):
                p = os.path.join(r, f); rel = os.path.relpath(p, f"{GRH}/src"); m = rel[:-5].replace("/", ".")
                if prefix is None or m == prefix or m.startswith(prefix + "."): out[m] = rel
    return out


def imports(t):
    return re.findall(r"^\s*(?:public\s+)?(?:meta\s+)?import\s+(\S+)", t, re.M)


def decl_table(text):
    """name -> dict(kind, sig, attrs, block)"""
    out = {}
    for b in blocks(text):
        s = strip_comments(b).strip()
        sd = split_decl(b)
        if sd:
            line = next(l for l in b.split("\n") if HDR.match(l)); name = HDR.match(line).group(2)
            out[name] = dict(kind="thm", sig=" ".join(strip_comments(sd[1]).split()), attrs=sorted(re.findall(r"@\[([^\]]*)\]", strip_comments(sd[0]))))
            continue
        m = NONTHM.match(s)
        if m:
            nm = re.match(r"\s*(\S+)", s[m.end():]); name = (m.group(1) + ":" + (nm.group(1) if nm else "")) if True else None
            out[name] = dict(kind="nonthm", block=" ".join(strip_comments(b).split()))
    return out


def make(prefix, taskdir):
    S = mods(prefix); allm = mods(); os.makedirs(taskdir, exist_ok=True)
    outside = "\n".join(strip_comments(open(f"{GRH}/src/{rel}").read()) for m, rel in allm.items() if m not in S)
    files = {}; targets = {}; ext_imports = set(); total = 0
    for m, rel in sorted(S.items()):
        t = open(f"{GRH}/src/{rel}").read(); files[rel] = t; total += size(t)
        ext_imports |= {i for i in imports(t) if i not in S}
        tab = decl_table(t); tg = []
        for name, d in tab.items():
            if d["kind"] == "nonthm": tg.append(name); continue
            short = name.split(".")[-1]
            used_out = re.search(r"(?<![\w'])" + re.escape(short) + r"(?![\w'])", outside) is not None
            if used_out or d["attrs"]: tg.append(name)
        targets[rel] = tg
        dst = f"{taskdir}/orig/{rel}"; os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, "w").write(t)
    n_thm = sum(1 for rel, t in files.items() for n, d in decl_table(t).items() if d["kind"] == "thm")
    n_tg_thm = sum(1 for rel in targets for n in targets[rel] if not n.startswith(tuple(k + ":" for k in ["def", "abbrev", "instance", "structure", "class", "inductive", "opaque", "axiom", "macro", "syntax", "notation", "elab", "irreducible_def"])))
    meta = dict(prefix=prefix, modules=sorted(S), files=sorted(files), targets=targets, allowed_external_imports=sorted(ext_imports),
                size_orig=total, n_theorems=n_thm, n_target_theorems=n_tg_thm)
    json.dump(meta, open(f"{taskdir}/meta.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in meta.items() if k not in ("targets", "files", "modules", "allowed_external_imports")}), "files", len(files))


def check(taskdir, sandbox, canddir, extra=None):
    meta = json.load(open(f"{taskdir}/meta.json")); res = dict(ok=False, problems=[]); total = 0
    if extra:
        ex = json.load(open(extra)); meta["targets"] = {k: sorted(set(v) | set(ex.get(k, []))) for k, v in meta["targets"].items()}
    Smods = set(meta["modules"])
    for rel in meta["files"]:
        cp = f"{canddir}/{rel}"
        if not os.path.exists(cp): res["problems"].append(f"missing file {rel}"); continue
        c = open(cp).read(); o = open(f"{taskdir}/orig/{rel}").read(); total += size(c)
        if BANNED.search(strip_comments(c)): res["problems"].append(f"{rel}: banned keyword {BANNED.search(strip_comments(c)).group(0).strip()}")
        bad_imp = [i for i in imports(c) if i not in Smods and i not in meta["allowed_external_imports"]]
        if bad_imp: res["problems"].append(f"{rel}: disallowed imports {bad_imp[:3]}")
        ot, ct = decl_table(o), decl_table(c)
        for name in meta["targets"][rel]:
            if name not in ct: res["problems"].append(f"{rel}: missing target {name}"); continue
            if ot[name]["kind"] == "nonthm":
                if ct[name]["block"] != ot[name]["block"]: res["problems"].append(f"{rel}: definition {name} changed")
            elif ct[name]["sig"] != ot[name]["sig"]: res["problems"].append(f"{rel}: statement of {name} changed")
            elif ct[name]["attrs"] != ot[name]["attrs"]: res["problems"].append(f"{rel}: attributes of {name} changed")
        for name, d in ct.items():  # no new non-theorem declarations
            if d["kind"] == "nonthm" and name not in ot: res["problems"].append(f"{rel}: new non-theorem declaration {name}")
        if not REMOTE: shutil.copy(cp, f"{sandbox}/src/{rel}")
    if REMOTE:   # ship the candidate files (tar over ssh) and build remotely
        sb, init = rsb(sandbox); fs = [rel for rel in meta["files"] if os.path.exists(f"{canddir}/{rel}")]
        tb = subprocess.run(["tar", "--no-xattrs", "--no-mac-metadata", "-cf", "-", "-C", canddir] + fs, capture_output=True, check=True, env=dict(os.environ, COPYFILE_DISABLE="1")).stdout
        with lean_slot(): r = remote(f"{init}cd {sb}/src && tar xf - && cd {sb} && lake build {' '.join(meta['modules'])}", 7200, tb)
        r = subprocess.CompletedProcess(r.args, r.returncode, r.stdout.decode(errors="replace"), r.stderr.decode(errors="replace"))
    else:
        with lean_slot(): r = subprocess.run([LAKE, "build"] + meta["modules"], cwd=sandbox, capture_output=True, text=True, timeout=7200)
    out = r.stdout + r.stderr
    errs = [l for l in out.split("\n") if re.search(r"error", l) and ".lean:" in l]
    if r.returncode != 0 or errs: res["problems"].append(f"build failed ({len(errs)} error lines)"); res["errors"] = "\n".join(errs[:60])[-8000:] or out[-4000:]
    if re.search(r"declaration uses [`']sorry[`']", out): res["problems"].append("uses sorry")
    res.update(size_orig=meta["size_orig"], size_cand=total)
    if not res["problems"]: res["ok"] = True; res["ratio_to_orig"] = round(total / meta["size_orig"], 3)
    return res


if __name__ == "__main__":
    if sys.argv[1] == "make": make(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "check":
        ex = sys.argv[sys.argv.index("--extra") + 1] if "--extra" in sys.argv else None
        r = check(*sys.argv[2:5], extra=ex); print(json.dumps(r) if "--json" in sys.argv else {k: v for k, v in r.items() if k != "errors"})
        if "--json" not in sys.argv and r.get("errors"): print(r["errors"])


def internal_uses(taskdir):
    """For each S file: its theorems used by OTHER S files (must be kept when files are compressed one at a time)."""
    meta = json.load(open(f"{taskdir}/meta.json")); txt = {rel: strip_comments(open(f"{taskdir}/orig/{rel}").read()) for rel in meta["files"]}
    out = {}
    for rel in meta["files"]:
        others = "\n".join(v for k, v in txt.items() if k != rel); keep = []
        for name, d in decl_table(open(f"{taskdir}/orig/{rel}").read()).items():
            if d["kind"] == "thm" and re.search(r"(?<![\w'])" + re.escape(name.split(".")[-1]) + r"(?![\w'])", others): keep.append(name)
        out[rel] = keep
    return out
