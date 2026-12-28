"""Opus sketches, the module fills: can a small trained prover finish proofs that Opus got *almost* right?

For each theorem Opus failed in a blueprint run (2 rounds, see bpwake.py):
  1. OPUS, ONE MORE CALL (round 3 with its saved attempts and Lean's errors, or a fresh attempt when none were saved).
     If it passes, Opus solved it with 3 calls (this is the baseline the module must beat).
  2. SKETCH: in Opus's last attempt, every failing step is cut out: the innermost `... by` block or `·` bullet that holds
     the error is replaced by `extract_goal using bphole_K; sorry` (an error at the top level cuts from that tactic to the
     end). Recompile, repeat up to 3 times, until the sketch compiles with only `sorry`. Lean prints each hole's goal as a
     standalone theorem.
  3. FILL: each arm's prover samples N proofs per hole (same prompt format as bpwake's prover arms), checked like bpwake.
  4. SPLICE: when every hole of an arm is filled, the hole proofs are put back into the sketch and the theorem is checked
     whole (fallback: the hole theorems go before the theorem as lemmas, and each hole becomes `apply bphole_K <;> assumption`).
  Result per theorem: opus3_ok, sketch (holes), and per arm: holes filled, whole proof ok.

    python bpfill.py RUN [--arms frozen,study] [--n 8] [--par 12] [--files K]
state: runs/bp/RUN/fill.jsonl (resume-safe)
"""
import concurrent.futures as cf, json, os, re, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpwake as B
S = B.S

HOLE = "set_option pp.coercions false in set_option pp.fieldNotation false in extract_goal using bphole_{k}"
OPENER_END = re.compile(r"\bby\s*$")
INLINE_BY = re.compile(r":=\s*by\s+\S")
BULLET = re.compile(r"^\s*[·.]\s")


def ind(l): return len(l) - len(l.lstrip())


def nocomment(l):
    i = l.find("--"); return l if i < 0 else l[:i]


def block_end(lines, i, col):
    """Last line index of the block that starts after line i: following lines indented more than col (blank lines allowed)."""
    e = i
    for j in range(i + 1, len(lines)):
        if not lines[j].strip(): continue
        if ind(lines[j]) > col: e = j
        else: break
    return e


OPENB, CLOSEB = "([{⟨", ")]}⟩"
def balanced(text):
    d = 0
    for c in text:
        if c in OPENB: d += 1
        elif c in CLOSEB:
            d -= 1
            if d < 0: return False
    return d == 0


def hole_for(lines, L, base):
    """-> (start, end, indent, inline) : the lines to replace for an error on line L of the proof (lines[0] is ' by').
    A block whose text does not balance its brackets (e.g. `⟨_, fun x ↦ by ... ⟩`) is not cut; its parent is tried."""
    def opener(i):
        l = nocomment(lines[i]).rstrip(); e = block_end(lines, i, ind(lines[i]))
        body = lambda a: balanced(" ".join(nocomment(x) for x in lines[a:e + 1]))
        if OPENER_END.search(l): return ("end", i + 1, e, None) if body(i + 1) else None
        if BULLET.match(lines[i]): return ("bullet", i, e, None) if body(i) else None
        m = INLINE_BY.search(l)
        if m and balanced(l[m.end() - 1:] + " " + " ".join(nocomment(x) for x in lines[i + 1:e + 1])): return ("inline", i, e, None)
        return None
    if L <= 0: return None                               # error at the statement / `by`: handled as a tail hole
    o = opener(L)
    if o:
        kind, s, e, _ = o
        if kind == "end":
            if e < s: return (s, s - 1, ind(lines[L]) + 2, "end-empty")
            return (s, e, ind(lines[s]), None)
        if kind == "bullet": return (s, e, ind(lines[s]), "bullet")
        return (s, e, ind(lines[s]), "inline")
    cur = ind(lines[L])
    for i in range(L - 1, 0, -1):
        if not lines[i].strip() or ind(lines[i]) >= cur: continue
        o = opener(i)
        if o:
            kind, s, e, _ = o
            if e >= L:
                if kind == "end": return (s, e, ind(lines[s]), None)
                return (s, e, ind(lines[s]), kind)
        cur = ind(lines[i])
        if cur <= base: break
    # top level: from the top-level tactic that holds L to the end of the proof
    s = next((i for i in range(L, 0, -1) if lines[i].strip() and ind(lines[i]) <= base), 1)
    return (s, len(lines) - 1, base, "tail")


def apply_hole(lines, h, k):
    s, e, col, kind = h
    pad = " " * col
    if kind == "bullet":
        new = [pad + "· " + HOLE.format(k=k), pad + "  sorry"]
    elif kind == "inline":
        l = lines[s]; m = INLINE_BY.search(nocomment(l))
        head = l[:m.start()] + ":= by"
        new = [head, " " * (ind(l) + 4) + HOLE.format(k=k), " " * (ind(l) + 4) + "sorry"]
    elif kind == "end-empty":
        return lines[:s] + [pad + HOLE.format(k=k), pad + "sorry"] + lines[s:]
    else:
        new = [pad + HOLE.format(k=k), pad + "sorry"]
    return lines[:s] + new + lines[e + 1:]


GOAL = re.compile(r"^theorem\s+(\S*?bphole_(\d+))\b(.*?):=\s*sorry", re.S | re.M)


def sketch(t, prefix, proof):
    """-> dict(ok, lines, goals{k: 'theorem bphole_k ...'}, why, iters)."""
    lines = proof.split("\n")
    if not lines or "by" not in lines[0]:
        return dict(ok=False, why="term-mode proof")
    base = min((ind(l) for l in lines[1:] if l.strip()), default=2)
    head = prefix + "\n\nset_option maxHeartbeats 1000000 in\n"; first = head.count("\n") + 1; off = first + t["stmt"].count("\n")   # extract_goal is slow on big goals; the final checks use the default
    k = 0; why = ""
    for it in range(4):
        body = "\n".join(lines)
        rc, out = B.lean(head + t["stmt"] + " :=" + body + "\n")
        if out == "error: timeout" or out.startswith("error: ssh"): return dict(ok=False, why="INFRA " + out[:100])
        n = len(lines)
        em = [(int(m.group(1)) - off, m.group(2)) for m in re.finditer(r":(\d+):\d+: error[^:]*: ?([^\n]*)", out) if first <= int(m.group(1)) <= off + n]
        errs = sorted({L for L, _ in em})
        if not errs:
            goals = {int(m.group(2)): "theorem bphole_" + m.group(2) + m.group(3).rstrip() for m in GOAL.finditer(out)}
            present = {int(x) for x in re.findall(r"bphole_(\d+)", body)}
            goals = {q: g for q, g in goals.items() if q in present}
            if present - set(goals): return dict(ok=False, why=f"holes without goal {sorted(present - set(goals))}", lines=lines)
            if not goals: return dict(ok=False, why="no holes (passes?)", lines=lines)
            return dict(ok=True, lines=lines, goals=goals, iters=it)
        if it == 3: why = "errors remain: " + "; ".join(m.group(0) for m in re.finditer(r":(\d+):\d+: error[^\n]*", out))[:300]; break
        hs = []
        for L in errs:
            if L <= 0 or L >= n:      # statement-level error: only `unsolved goals` (the proof stops early) can be fixed, by a tail hole
                if any(L2 == L and "unsolved goals" in msg for L2, msg in em): hs.append((n, n - 1, base, "end-empty")); continue
                return dict(ok=False, why="statement-level error: " + "; ".join(msg for L2, msg in em if L2 == L)[:200], lines=lines)
            h = hole_for(lines, L, base)
            if h: hs.append(h)
        # drop holes nested inside another hole in this round (keep the outer, it contains the error too), apply bottom-up
        hs = sorted(set(hs), key=lambda h: (h[0], -h[1]))
        keep = []
        for h in hs:
            if keep and h[0] >= keep[-1][0] and h[1] <= keep[-1][1] and keep[-1][3] != "end-empty": continue
            keep.append(h)
        if any(h[3] == "tail" and h[0] <= 1 for h in keep): return dict(ok=False, why="hole = whole proof")
        for h in sorted(keep, key=lambda h: -h[0]):
            k += 1; lines = apply_hole(lines, h, k)
        # holes inside a newly cut region vanish; holes whose own line errored are kept as they are
    return dict(ok=False, why=why or "sketch failed", lines=lines)


def splice(lines, k, proof):
    """Replace hole k (its two lines) with the prover's proof of bphole_k."""
    i = next(j for j, l in enumerate(lines) if l.strip().endswith(f"bphole_{k}"))
    l = lines[i]; col = ind(l); bullet = l.lstrip().startswith("·")
    if bullet: col += 2
    p = proof.strip("\n")
    if p.lstrip().startswith("by"):
        rest = p.lstrip()[2:]
        body = [x for x in rest.split("\n")]
        first_line = body[0].strip(); tail = body[1:]
        m = min((ind(x) for x in tail if x.strip()), default=0)
        new = ([first_line] if first_line else []) + [x[m:] for x in tail]
    else:
        new = ["exact " + p.strip().split("\n")[0]] + p.strip().split("\n")[1:]
    new = [(" " * col + x) if x.strip() else "" for x in new]
    if bullet: new[0] = " " * (col - 2) + "· " + new[0].lstrip()
    return lines[:i] + new + lines[i + 2:]


# arm "portfolio": no model, a fixed list of Lean automation tactics (how routine are the holes?); fast and slow ones in separate batches
PORTFOLIO = [["simp_all", "simp [*] at *", "omega", "linarith", "nlinarith", "positivity", "norm_num [*] at *", "field_simp", "ring_nf",
              "tauto", "decide", "rfl", "assumption", "trivial", "fun_prop", "exact le_rfl", "constructor <;> simp_all"],
             ["aesop", "grind", "exact?", "continuity", "measurability", "simp_all [mul_comm, mul_assoc, mul_left_comm]"]]


def fill(arm, t, prefix, lib, sk, n):
    goals = sk["goals"]; got = {}
    for q, g in goals.items():
        ht = dict(name=f"bphole_{q}", stmt=g)
        if arm == "portfolio":
            proofs, res = [], []
            for grp in PORTFOLIO:
                ps = [" by\n  " + x for x in grp]; proofs += ps; res += B.check(ht, prefix, ps)
        else:
            prompt = B.NOCOT.format(name=ht["name"], code=(lib + prefix + "\n\n" + g + " := by\n  sorry")[-8000:])
            outs = B.prover(arm, prompt, n)
            proofs = [B.extract(o, ht["name"]) for o in outs]
            res = B.check(ht, prefix, proofs)
        good = [proofs[i] for i, (ok, _) in enumerate(res) if ok]
        if good: got[q] = min(good, key=S.size)
    r = dict(holes=len(goals), filled=len(got), ok=False)
    if len(got) < len(goals): return r
    lines = sk["lines"]
    for q, p in got.items(): lines = splice(lines, q, p)
    whole = "\n".join(lines)
    ok, err = B.check(t, prefix, [whole])[0]
    if ok: return dict(r, ok=True, proof=whole, how="splice")
    # fallback: hole theorems as lemmas before the theorem
    lem = "\n\n".join(goals[q] + " :=" + got[q].rstrip() for q in goals)
    lines = sk["lines"]
    for q in goals:
        i = next(j for j, l in enumerate(lines) if l.strip().endswith(f"bphole_{q}"))
        l = lines[i]; col = ind(l)
        if l.lstrip().startswith("·"): lines = lines[:i] + [" " * col + f"· apply bphole_{q} <;> assumption"] + lines[i + 2:]
        else: lines = lines[:i] + [" " * col + f"apply bphole_{q} <;> assumption"] + lines[i + 2:]
    ok2, err2 = B.check(t, prefix + "\n\n" + lem, ["\n".join(lines)])[0]
    if ok2: return dict(r, ok=True, proof="\n".join(lines), lemmas=lem, how="lemmas")
    return dict(r, why=("splice: " + err)[:300] + " | lemmas: " + err2[:200])


def main():
    run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run)
    arms = []
    for a in B.arg("--arms", "frozen,study").split(","):     # NAME@PORT = an extra served model (served-model-name NAME)
        if "@" in a: a, port = a.split("@"); B.ARMS[a] = dict(url=f"http://localhost:{port}/v1", model=a)
        arms.append(a)
    n = B.arg("--n", 8); skip = B.arg("--skip-files", 0)
    tasks = json.load(open(f"{rd}/tasks.json")); order = B.region_files(tasks[0]["file"].split("/")[0] + "/" + tasks[0]["file"].split("/")[1])
    order = [f for f in order if any(t["file"] == f for t in tasks)][:B.arg("--files", 999)]
    test_files = set(order[skip:])
    op = {}
    for l in open(f"{rd}/opus.jsonl"):
        r = json.loads(l); op[r["key"]] = r
    out = f"{rd}/" + B.arg("--out", "fill.jsonl")
    prev = {}
    if "--from-fill" in sys.argv:          # reuse the Opus round-3 results and sketches of an earlier pass; run only the arms
        for l in open(f"{rd}/" + B.arg("--from-fill", "fill.jsonl")):
            r = json.loads(l); prev[r["key"]] = r
    done = {json.loads(l)["key"] for l in open(out)} if os.path.exists(out) else set()
    key = lambda t: t["file"] + "::" + t["name"]
    todo = [t for f in order for t in tasks if t["file"] == f and key(t) in op and not op[key(t)]["ok"]
            and not re.match(r"(EXC|INFRA)", op[key(t)]["why"]) and key(t) not in done and t["file"] in test_files]
    if prev: todo = [t for t in todo if key(t) in prev]
    print(f"{len(todo)} Opus failures to try; arms {arms}", flush=True)
    lock = threading.Lock()

    def one(t):
        try:
            prefix, lib = B.context(t, tasks, order)
            if prev:
                rec = {k: v for k, v in prev[key(t)].items() if k in ("key", "file", "name", "att_saved", "opus3_ok", "sketch", "sketch_proof", "goals")}
                if rec.get("sketch", {}).get("ok"):
                    lines = rec["sketch_proof"].split("\n"); goals = {int(q): g for q, g in rec["goals"].items()}
                    if not any("pp.coercions" in l for l in lines):     # old-style holes: reprint the goals with explicit coercions
                        lines = [l.replace("extract_goal using bphole_", HOLE.split("extract_goal")[0] + "extract_goal using bphole_") for l in lines]
                        head = prefix + "\n\nset_option maxHeartbeats 1000000 in\n"
                        rc, lout = B.lean(head + t["stmt"] + " :=" + "\n".join(lines) + "\n")
                        goals = {int(m.group(2)): "theorem bphole_" + m.group(2) + m.group(3).rstrip() for m in GOAL.finditer(lout)}
                        rec["goals"] = goals; rec["sketch_proof"] = "\n".join(lines); rec["reprinted"] = True
                    present = {int(x) for x in re.findall(r"bphole_(\d+)", "\n".join(lines))}
                    if goals and present <= set(goals):
                        sk = dict(lines=lines, goals=goals)
                        for a in arms: rec[a] = fill(a, t, prefix, lib, sk, n)
                    else: rec["sketch"] = dict(rec["sketch"], ok=False, why="reprint failed")
                raise StopIteration
            r0 = op[key(t)]; att = r0.get("att") or []
            code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
            prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
            hist = "".join(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(a['proof'] or '').rstrip()}\n```\nLean reported:\n{a['err']}\nFix it." for a in att)
            o3 = B.opus(prompt + hist); p3 = B.extract(o3, t["name"])
            ok3, err3 = B.check(t, prefix, [p3])[0]
            rec = dict(key=key(t), file=t["file"], name=t["name"], att_saved=len(att), opus3_ok=ok3)
            if ok3: rec["opus3_proof"] = p3
            else: rec["opus3_attempt"] = dict(proof=p3, err=(err3 or "")[:3000])
            # sketch from Opus's latest failed attempt (the round-3 one if it produced a proof, else the saved one)
            cands = [p for p in [p3] + [a["proof"] for a in reversed(att)] if p]
            sk = dict(ok=False, why="no attempt")
            for p in cands[:2]:
                sk = sketch(t, prefix, p)
                if sk["ok"]: break
            rec["sketch"] = dict(ok=sk["ok"], why=sk.get("why", ""), holes=len(sk.get("goals", {})), iters=sk.get("iters"))
            if sk["ok"]:
                rec["sketch_proof"] = "\n".join(sk["lines"]); rec["goals"] = sk["goals"]
                for a in arms: rec[a] = fill(a, t, prefix, lib, sk, n)
        except StopIteration: pass
        except Exception as e:
            rec = dict(key=key(t), file=t["file"], name=t["name"], exc=f"{type(e).__name__}: {e}"[:300])
        with lock:
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
            print(t["name"], "opus3", rec.get("opus3_ok"), "sketch", rec.get("sketch", {}).get("holes"), rec.get("sketch", {}).get("why", "")[:60],
                  " ".join(f"{a}:{rec[a]['filled']}/{rec[a]['holes']}{'*' if rec[a]['ok'] else ''}" for a in arms if a in rec), rec.get("exc", ""), flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex:
        list(ex.map(one, todo))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
