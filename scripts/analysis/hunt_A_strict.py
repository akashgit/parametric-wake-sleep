"""Track A strict check of a step/piece proof (criterion 4 at the step level): the proof compiles after the REAL file prefix (the
development's own proofs, not the elided prefix the models saw) followed by the item's stated dependencies (earlier ladder steps /
plan pieces, as in its check context), the statement is the ladder's exactly (we write it), no banned token, clean exit, no `sorry`
warning on the item, and `#print axioms` lists only propext / Classical.choice / Quot.sound, except sorryAx that comes only through the
stated dependencies (reported; with --fill the dependencies get proofs from any source first, so the chain is sorry-free if possible).
    LEAN_REMOTE=... python3 scripts/analysis/hunt_A_strict.py --proofs FILE.jsonl  (lines: {"id":..., "proof":..., "who":...})
  -> runs/bp/hunt/A/strict.jsonl"""
import json, os, re, sys, concurrent.futures as cf, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); OUT = B.arg("--out", f"{A}/strict.jsonl")
BANNED = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|extern|skipKernelTC|decide\s*\+\s*kernel|ofReduceBool)\b")
STD = {"propext", "Classical.choice", "Quot.sound"}
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
C = {c["id"]: c for c in jl(f"{A}/cands.jsonl")}; RUNS = {}; lock = threading.Lock()


def run_data(run):
    with lock:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); RUNS[run] = (tasks, order, {key(t): t for t in tasks})
        return RUNS[run]


def fill_proofs(c):
    """name -> a verified proof from any source (prover arms of the clean rounds, Opus step attempts), for the item's dependencies."""
    P = {}
    if c["src"] not in ("clean", "nev", "extra", "stuck", "retr", "plan"): return P
    rd = os.path.join(B.ROOT, "runs/bp", c["run"])
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if x["ok"] and x["key"].split("##")[0] == c["root"] and x.get("proof"): P.setdefault(x["step"], x["proof"])
    for x in jl(f"{rd}/opus_steps.jsonl"):
        if x.get("ok") and x["key"] == c["root"] and x.get("proof"): P.setdefault(x["step"], x["proof"])
    return P


def strict(c, proof, fill=None):
    tasks, order, TK = run_data(c["run"]); t = TK[c["root"]]
    tp, _ = T.context(t, tasks, order); assert c["ctx"].startswith(tp), "context does not start with the elided prefix"
    rest = c["ctx"][len(tp):]
    deps = [m.group(1) for m in re.finditer(r"(?:theorem|lemma)\s+(\S+)", rest)]
    used = [d for d in deps if re.search(r"(?<![\w'])" + re.escape(T.short(d)) + r"(?![\w'])", proof)]
    filled = []
    if fill:
        for d in deps:
            if d in fill:
                pat = re.compile(r"((?:theorem|lemma)\s+" + re.escape(d) + r"(?![\w'.])(?:(?!\n\n).)*?) := by\n  sorry", re.S)
                new, k = pat.subn(lambda m: m.group(1) + " :=" + fill[d].rstrip(), rest, count=1)
                if k: rest = new; filled.append(d)
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read())
    real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real); real = real[:m.start()] if m else real
    nm = re.sub(r"\.(\{.*)?$", "", c["step"])
    head = real + rest + "\n\n"; first = (real + "\n").count("\n") + 1; item_line = head.count("\n") + 1
    src = head + c["stmt"] + " :=" + proof.rstrip() + f"\n\n#print axioms {nm}\n"
    why = []
    if BANNED.search(B.S.strip_comments(proof)): why.append("banned token")
    for attempt in range(3):
        rc, o = B.lean(src)
        infra = o.startswith("error: ") or (rc != 0 and not re.search(r": error", o))
        if not infra: break
    E = [(int(x.group(1)), x.group(0)) for x in re.finditer(r":(\d+):\d+: error[^\n]*", o)]
    errs = [e for l, e in E if l >= first]; perr = [e for l, e in E if l < first]     # errors inside the development's own prefix are pre-existing
    sor_item = [x for x in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(x.group(1)) >= item_line]
    sor_deps = sorted({int(x.group(1)) for x in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if first <= int(x.group(1)) < item_line})
    ax = re.search(r"depends on axioms: \[([^\]]*)\]", o); axs = {a.strip() for a in ax.group(1).split(",")} if ax else set()
    if not infra:
        if errs or (rc != 0 and not perr): why.append("compile: " + (errs[0][:300] if errs else f"exit {rc}"))
        if sor_item: why.append("the item itself uses sorry")
        if axs - STD - {"sorryAx"}: why.append(f"non-standard axioms {sorted(axs - STD - {'sorryAx'})}")
        if "sorryAx" in axs and not [d for d in used if d not in filled] and not perr: why.append("sorryAx although no sorry'd dependency is used")
        if not ax and "does not depend on any axioms" not in o: why.append("no #print axioms output")
    return dict(ok=not infra and not why, infra=infra, axioms=sorted(axs), why=why, prefix_errors=perr[:3], deps_used=used, deps_filled=filled,
                sorry_via_deps="sorryAx" in axs, n_dep_decls_with_sorry=len(sor_deps), out_tail=o[-300:] if (infra or why) else "")


if __name__ == "__main__":
    jobs = jl(B.arg("--proofs", "")); fillc = {}
    def one(j):
        c = C[j["id"]]
        if "--fill" in sys.argv:
            with lock:
                if c["id"] not in fillc: fillc[c["id"]] = fill_proofs(c)
        r = strict(c, j["proof"], fillc.get(c["id"]))
        rec = dict(id=j["id"], who=j.get("who"), proof=j["proof"], fill="--fill" in sys.argv, **r)
        with lock:
            with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
            print("strict", j["id"][-60:], j.get("who"), "PASS" if rec["ok"] else ("INFRA" if rec["infra"] else "FAIL " + "; ".join(rec["why"])[:200]), rec["axioms"], flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, jobs))
