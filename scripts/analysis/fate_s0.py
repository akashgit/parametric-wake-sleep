"""S0 of the paper (docs/paper/main.tex, Sec. 'S0: Rarity screen on FATE'): one fresh Opus session of 4 attempts with Lean feedback per
valid FATE-H / FATE-X problem (the procedure of vh_screen.py / B.opus_task, adapted to standalone `import Mathlib` files).
Strata: solved at attempt 1-2 = easy, 3-4 = medium, unsolved = hard. These are SELECTION attempts only.

Items: runs/bp/fate/src/{FATE-H,FATE-X}/repo/FATE{H,X}/{i}.lean (untrusted third-party data, not in git).
  excluded: statements that do not elaborate in our Lean/Mathlib (X-9, X-38, H-51, H-89, H-93, H-98);
            FATE-X problems reported false as formalized (X-13, 23, 45, 60, 70, 74, 77, 82, 86).
  fixed:    X-41 `def ideal_x`, `abbrev SInvA` -> `noncomputable ...` (computability annotation only; meaning unchanged).
Order: one fixed random permutation (seed 0), so a run stopped by the cap screens a random subset.
Cap: --cap-usd (default 90) on this OPUS_TAG's ledger spend, checked before every Opus call; an interrupted session is recorded as
`capped` (neither solved nor hard) and re-run on resume.

Usage: OPUS_TAG=fate_S0 LEAN_REMOTE=wsp.minic LEAN_THREADS=2 python3 scripts/analysis/fate_s0.py run [--par 12] [--cap-usd 90]
       python3 scripts/analysis/fate_s0.py items       (write runs/bp/fate/items.json and check every statement compiles with sorry)
       python3 scripts/analysis/fate_s0.py audit       (strict audit of every solve -> runs/bp/fate/S0_audit.jsonl)
       python3 scripts/analysis/fate_s0.py report      (strata -> runs/bp/fate/S0.jsonl)"""
import concurrent.futures as cf, hashlib, json, os, random, re, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B

FD = os.path.join(B.ROOT, "runs/bp/fate"); SRC = os.path.join(FD, "src")
SCREEN = os.path.join(FD, "S0_screen.jsonl"); AUDIT = os.path.join(FD, "S0_audit.jsonl")
EXCL_BAD = {"X-9", "X-38", "H-51", "H-89", "H-93", "H-98"}
EXCL_FALSE = {f"X-{i}" for i in (13, 23, 45, 60, 70, 74, 77, 82, 86)}
FIX = {"X-41": [("\ndef ideal_x", "\nnoncomputable def ideal_x"), ("\nabbrev SInvA", "\nnoncomputable abbrev SInvA")]}
B.KW = re.compile(r"(?<![\w.'])(?:let|have|letI|haveI)\s")   # FATE statements use `letI ... := by decide` (H-39): not the end of the statement
CAP = B.arg("--cap-usd", 90.0)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
lock = threading.Lock()
FATE_BRIEF = """You are proving one theorem stated in Lean 4 with Mathlib (Lean v4.35.0, a recent Mathlib). Below: the file up to the theorem (any definitions it uses are included), then the theorem with its informal statement as a doc comment.

Write a complete proof. Rules: no `sorry`, `admit`, `native_decide` or new axioms; do not change the statement. Output exactly one ```lean4 code block containing the theorem with its proof (the statement line(s) followed by `:= by ...` or a term)."""


def load_items():
    """-> list of dict(id, ds, i, name, stmt, prefix, md5): prefix = the file up to the theorem block, stmt = doc comment + statement."""
    out = []
    for ds, sub in (("H", "FATE-H/repo/FATEH"), ("X", "FATE-X/repo/FATEX")):
        for i in range(1, 101):
            pid = f"{ds}-{i}"
            if pid in EXCL_BAD or pid in EXCL_FALSE: continue
            s = open(os.path.join(SRC, sub, f"{i}.lean")).read()
            for a, b in FIX.get(pid, []):
                assert a in s, (pid, a); s = s.replace(a, b)
            bl = B.blocks(s)
            k = [j for j, b in enumerate(bl) if B.split_decl(b) and re.search(r"\b(theorem|lemma)\s", B.split_decl(b)[0]) and "sorry" in B.split_decl(b)[2]]
            assert len(k) == 1, pid
            pre, st, _ = B.split_decl(bl[k[0]])
            name = re.search(r"(?:theorem|lemma)\s+(\S+)", pre).group(1)
            prefix = "\n\n".join(b.rstrip() for b in bl[:k[0]])
            stmt = (pre + st).rstrip()
            out.append(dict(id=pid, ds=ds, i=i, name=name, stmt=stmt, prefix=prefix, md5=hashlib.md5(s.encode()).hexdigest()))
    return out


def tag_spent():
    tag = os.environ.get("OPUS_TAG", ""); tot = 0.0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("tag") == tag: tot += r.get("cost", 0)
    return tot


def session(x, rounds=4):
    """B.opus_task with FATE_BRIEF, a cap check before every attempt, and INFRA checks re-run (never counted as attempts)."""
    t = dict(name=x["name"], stmt=x["stmt"]); prefix = x["prefix"]
    prompt = FATE_BRIEF + "\n\n```lean4\n" + (prefix + "\n\n" + x["stmt"] + " := by\n  sorry")[-30000:] + "\n```"
    hist, att, use, err = [], [], [], ""
    for r in range(rounds):
        if tag_spent() >= CAP: return dict(ok=False, capped=True, rounds=r, att=att, use=use, why=f"cap ${CAP} reached")
        B._ouse.all = []; o = B.opus(prompt + "".join(hist)); use += list(B._ouse.all)
        p = B.extract(o, x["name"])
        for k in range(4):
            ok, err = B.check(t, prefix, [p])[0]
            if not err.startswith("INFRA"): break
            time.sleep(60 * (k + 1))
        if ok: return dict(ok=True, proof=p, rounds=r + 1, att=att, use=use)
        if err.startswith("INFRA"): return dict(ok=False, infra=True, why=err, rounds=r + 1, att=att, use=use)
        att.append(dict(proof=p, err=(err or "no proof found")[:3000], empty=not (o or "").strip()))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{x['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    return dict(ok=False, why=(err or "")[:400], rounds=rounds, att=att, use=use)


def one(x):
    m = session(x); u = m.pop("use")
    rec = dict(id=x["id"], ds=x["ds"], name=x["name"], md5=x["md5"], **m, use=u, tot=sum(a["ctx"] + a["out"] for a in u),
               out=sum(a["out"] for a in u), usd=round(sum(a["cost"] for a in u), 4))
    with lock, open(SCREEN, "a") as f: f.write(json.dumps(rec) + "\n")
    print("S0", x["id"], x["name"][:40], "ok" if m["ok"] else ("CAPPED" if m.get("capped") else ("INFRA" if m.get("infra") else "fail")),
          m["rounds"], f"${rec['usd']}", flush=True)


def run():
    X = load_items(); random.Random(0).shuffle(X)
    done = {y["id"] for y in jl(SCREEN) if not y.get("infra") and not y.get("capped")}
    todo = [x for x in X if x["id"] not in done]
    print(f"items {len(X)} (H {sum(x['ds']=='H' for x in X)}, X {sum(x['ds']=='X' for x in X)}); done {len(done)}; todo {len(todo)}; "
          f"tag spent ${tag_spent():.2f} of cap ${CAP}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex: list(ex.map(one, todo))
    print("=== DONE", flush=True)


def items_check():
    X = load_items()
    json.dump([{k: x[k] for k in ("id", "ds", "i", "name", "md5")} for x in X], open(os.path.join(FD, "items.json"), "w"), indent=0)
    def chk(x):
        rc, o = B.lean(x["prefix"] + "\n\n" + x["stmt"] + " := by\n  sorry\n")
        errs = re.findall(r":\d+:\d+: error[^\n]*", o); sw = re.search(r"declaration uses [`']sorry[`']", o)
        return x["id"], (not errs and bool(sw)), (errs[:1] or [o[-150:]] if errs or not sw else [])
    with cf.ThreadPoolExecutor(B.arg("--par", 16)) as ex: R = list(ex.map(chk, X))
    bad = [r for r in R if not r[1]]
    print(f"{len(X)} items, {len(X) - len(bad)} compile with sorry; bad: {bad}")
    print("items md5", hashlib.md5(json.dumps([x["md5"] for x in X]).encode()).hexdigest())


STD = {"propext", "Classical.choice", "Quot.sound"}
KC_DIR = "/tmp/fate_kc"


def audit_one(x, proof):
    """Strict audit: original statement (from the untouched source + listed fixes) after the original file prefix; no banned tokens;
    no sorry warning; `#print axioms` standard only; then an independent kernel re-check: the file is compiled to an .olean and its
    declarations are replayed through Lean's kernel by `leanchecker` (fresh process)."""
    why = []
    if proof is None: return ["no proof"]
    if B.S.BANNED.search(B.S.strip_comments(proof)): return ["banned token"]
    src = x["prefix"] + "\n\n" + x["stmt"] + " :=" + proof.rstrip() + "\n"; first = x["prefix"].count("\n") + 3
    for k in range(3):
        rc, o = B.lean(src + f"\n#print axioms {x['name']}\n")
        if o.startswith("error:"): time.sleep(60); continue
        why = [e.group(0)[:200] for e in re.finditer(r":(\d+):\d+: error[^\n]*", o)][:1]
        if re.search(r"declaration uses [`']sorry[`']", o): why.append("sorry warning")
        ax = re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", o)
        got = [set(a.strip() for a in a_.split(",") if a.strip()) for n_, a_ in ax if n_ == x["name"] or n_.endswith("." + x["name"])]
        if not got: why.append("no axioms output")
        elif got[-1] - STD: why.append(f"axioms {sorted(got[-1] - STD)}")
        break
    else: return ["INFRA: lean unavailable"]
    if why: return why
    mod = "FateAudit" + re.sub(r"\W", "", x["id"]) + hashlib.md5(proof.encode()).hexdigest()[:8]
    cmd = (f"cd {B.S.RBASE}/grh && mkdir -p {KC_DIR} && f={KC_DIR}/{mod}.lean && cat > $f && "
           f"timeout -s KILL 1500 lake env lean --root={KC_DIR} -M {B.LEAN_MEM} -j {B.LEAN_J} -o {KC_DIR}/{mod}.olean $f > {KC_DIR}/{mod}.log 2>&1; rc=$?; "
           f"if [ $rc -ne 0 ]; then echo COMPILE_FAIL $rc; tail -5 {KC_DIR}/{mod}.log; exit 0; fi; "
           f"timeout -s KILL 1500 lake env bash -c 'LEAN_PATH=$LEAN_PATH:{KC_DIR} leanchecker {mod}' 2>&1 | tail -5; echo KC_RC ${{PIPESTATUS[0]}}; "
           f"rm -f {KC_DIR}/{mod}.*")
    for k in range(3):
        try: r = B._remote(0, cmd, 3200, src.encode()); o = (r.stdout + r.stderr).decode(errors="replace")
        except Exception as e: o = f"error: {e}"
        if "KC_RC" in o or "COMPILE_FAIL" in o: break
        time.sleep(60)
    if "KC_RC 0" not in o: why.append("kernel re-check failed: " + o[-300:])
    return why


def audit():
    X = {x["id"]: x for x in load_items()}; done = {y["id"] for y in jl(AUDIT) if not any("INFRA" in w for w in y["why"])}
    todo = [y for y in jl(SCREEN) if y.get("ok") and y["id"] not in done]
    def go(y):
        why = audit_one(X[y["id"]], y["proof"]); rec = dict(id=y["id"], name=y["name"], ok=not why, why=why)
        with lock, open(AUDIT, "a") as f: f.write(json.dumps(rec) + "\n")
        print("AUDIT", y["id"], y["name"][:40], "PASS" if not why else why, flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(go, todo))


def report():
    X = load_items(); S = {}
    for y in jl(SCREEN):
        if not y.get("infra") and not y.get("capped"): S[y["id"]] = y
    A = {}
    for y in jl(AUDIT): A[y["id"]] = y
    rows, n = [], {"easy": 0, "medium": 0, "hard": 0, "unscreened": 0, "audit_fail": 0}
    for x in X:
        y = S.get(x["id"])
        if y is None: st = "unscreened"
        elif y["ok"] and not A.get(x["id"], {}).get("ok"): st = "audit_fail" if x["id"] in A else "unaudited"
        elif y["ok"]: st = "easy" if y["rounds"] <= 2 else "medium"
        else: st = "hard"
        n[st] = n.get(st, 0) + 1
        rows.append(dict(id=x["id"], ds=x["ds"], name=x["name"], md5=x["md5"], stratum=st, rounds=y and y["rounds"], ok=y and y["ok"],
                         empty_attempts=y and sum(a.get("empty", False) for a in y["att"]), tot=y and y["tot"], usd=y and y["usd"]))
    with open(os.path.join(FD, "S0.jsonl"), "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    for ds in ("H", "X"):
        R = [r for r in rows if r["ds"] == ds]
        print(f"FATE-{ds}: {len(R)} items; " + ", ".join(f"{k} {sum(r['stratum'] == k for r in R)}" for k in ("easy", "medium", "hard", "unscreened", "audit_fail", "unaudited")))
    att = [r["rounds"] for r in rows if r["ok"]]
    print("solved at attempt 1-4:", [att.count(k) for k in (1, 2, 3, 4)], " spend $%.2f, tokens %.2fM" % (sum(r["usd"] or 0 for r in rows), sum(r["tot"] or 0 for r in rows) / 1e6))


if __name__ == "__main__":
    {"run": run, "items": items_check, "audit": audit, "report": report}[sys.argv[1]]()
