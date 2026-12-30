"""Adaptive practice protocol (HANDOFF §2 P4; the user's main contribution, 29 Dec 2026).
Targets: Opus-stuck ladder steps that nothing has ever proved (stuck_pool.jsonl, never solved in the rounds or in P1).
Every round, for each target, OPUS (the coach) sees the practice so far (which practice lemmas the small prover proved, its failed
attempts with Lean's errors) and writes new practice lemmas plus a proof of the target from the lemmas. The small prover practises
(N attempts per unproved lemma and N on the target), Lean checks every attempt, and the prover is fine-tuned (LoRA on bpc3) on its
own verified proofs between rounds. A target is solved when the prover proves it directly, or proves every lemma a valid
coach proof of the target uses (checked by compiling the whole thing with no sorry).
Arms (same targets, same attempts per round):
  A  adaptive + training      : the protocol (Opus coaches every round; adapter A_r trained on A's proofs)
  B  static + training        : only the round-1 lemmas and proof, never changed (adapter B_r on B's proofs)
  C  adaptive, no training    : A's lemmas each round, sampled by plain bpc3 (isolates training from Opus's re-planning)
  E  more attempts            : plain bpc3 on the target only, as many attempts as A spent on that target in the round
Modes (NAME = experiment dir runs/bp/adapt/NAME):
  adaptive.py NAME select --n 40 [--seed 0]
  adaptive.py NAME coach --round R [--par 10]                       (Opus; Lean via LEAN_REMOTE)
  adaptive.py NAME practice --round R --arm A --models SERVED@PORT,... [--shard i/k] [--par 6]
  adaptive.py NAME solve --round R --arm A
  adaptive.py NAME data --round R --arm A                            -> data/A_R.jsonl (training pairs)
  adaptive.py NAME opusctrl [--par 4]                                (Opus alone on targets A solved)
  adaptive.py NAME report"""
import collections, concurrent.futures as cf, itertools, json, os, random, re, sys, threading, zlib
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
NAME, MODE = sys.argv[1], sys.argv[2]
D = os.path.join(B.ROOT, "runs/bp/adapt", NAME); os.makedirs(f"{D}/data", exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
N, MAXACT, CH = B.arg("--n", 32), B.arg("--max-active", 8), 16
R = B.arg("--round", 0); lock = threading.Lock()
TGT = "__target__"


def W(name, rec):
    with lock, open(f"{D}/{name}", "a") as f: f.write(json.dumps(rec) + "\n")


RUNS = {}
def run_data(run):
    with lock:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
            RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                             L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")})
        return RUNS[run]


def tinfo(x):
    """file context of a target step: (lib, ctx = elided file prefix + the ladder's earlier steps as sorry, name, stmt)."""
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; r = Dd["L"][x["key"]]; i = x["idx"]; nm, stmt = r["steps"][i]
    prefix, _ = T.context(t, Dd["tasks"], Dd["order"]); lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"])
    ctx = prefix + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in r["steps"][:i]) if i else "")
    return lib, ctx, nm, stmt


# ---------------------------------------------------------------- state
def targets(): return json.load(open(f"{D}/targets.json"))
def curr():
    """A's curriculum per target, append-only: {tid: {"lemmas": [{name, stmt, round}], "asm": [{round, proof}]}} (valid ones only)."""
    return json.load(open(f"{D}/curr.json")) if os.path.exists(f"{D}/curr.json") else {}
def save_curr(c):
    with lock:
        json.dump(c, open(f"{D}/curr.json.tmp", "w")); os.replace(f"{D}/curr.json.tmp", f"{D}/curr.json")
def arm_curr(arm, tid, c):
    """B practises only the round-1 lemmas and proof; A and C the full curriculum."""
    cc = c.get(str(tid), {"lemmas": [], "asm": []})
    if arm == "B": return {"lemmas": [l for l in cc["lemmas"] if l["round"] == 1], "asm": [a for a in cc["asm"] if a["round"] == 1]}
    return cc
def results(arm, upto):
    """(tid, item) -> list of records of this arm in rounds <= upto."""
    out = collections.defaultdict(list)
    for x in jl(f"{D}/res.jsonl"):
        if x["arm"] == arm and x["round"] <= upto: out[(x["tid"], x["item"])].append(x)
    return out
def proved(arm, upto):
    """(tid, item) -> verified proofs (shortest first)."""
    out = {}
    for k, recs in results(arm, upto).items():
        ps = sorted({p for r in recs for p in r.get("proofs", [])}, key=len)
        if ps: out[k] = ps
    return out
def solved(arm, upto):
    return {x["tid"]: x for x in jl(f"{D}/solved.jsonl") if x["arm"] == arm and x["round"] <= upto and x["solved"]}


def item_ctx(ctx, lemmas, item, allowed):
    """context for practising `item`: the target's context plus the earlier practice lemmas that are ALREADY PROVED (`allowed`), as
    facts. Unproved lemmas are never available, so every verified proof is a real proof (given the proved lemmas)."""
    pre = lemmas if item == TGT else lemmas[:[l["name"] for l in lemmas].index(item)]
    pre = [l for l in pre if l["name"] in allowed]
    return ctx + ("\n\n" + "\n\n".join(l["stmt"] + " := by\n  sorry" for l in pre) if pre else "")


# ---------------------------------------------------------------- select
if MODE == "select":
    P1 = os.path.join(B.ROOT, "runs/bp/p1"); cracked = set(); slow = collections.Counter()
    for f in os.listdir(P1):
        if not f.endswith(".jsonl") or f.startswith("smoke"): continue
        for x in jl(f"{P1}/{f}"):
            if x.get("ok"): cracked.add((x["key"], x["step"]))
            if re.search(r"excessive time|timeout|memory", x.get("why", "")): slow[(x["key"], x["step"])] += 1
    pool = [x for x in jl(os.path.join(B.ROOT, "runs/bp/stuck_pool.jsonl"))
            if not x["proved_by"] and (x["key"], x["step"]) not in cracked and slow[(x["key"], x["step"])] == 0]
    single = [x for x in pool if x["stuck_ladder"] and len(x["left_union"]) == 1]          # one cracked step = one theorem
    rng = random.Random(B.arg("--seed", 0)); byrun = collections.defaultdict(list)
    for x in single: byrun[x["run"]].append(x)
    for v in byrun.values(): rng.shuffle(v)
    n = B.arg("--n", 40); pick = []
    for x in itertools.chain.from_iterable(itertools.zip_longest(*byrun.values())):    # round-robin over the four sets
        if x and len(pick) < n: pick.append(x)
    out = [dict(tid=i, run=x["run"], key=x["key"], step=x["step"], idx=x["idx"]) for i, x in enumerate(pick)]
    json.dump(out, open(f"{D}/targets.json", "w"), indent=1)
    print(f"{len(pool)} never-solved stuck steps without slow checks; {len(single)} are the only open step of their ladder; picked {len(out)}:",
          collections.Counter(x["run"] for x in out)); sys.exit()


# ---------------------------------------------------------------- coach (Opus)
COACH = """You are the COACH of a small automated Lean prover (a 7B model) working on one hard lemma of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. The prover writes SHORT proofs well (a few tactics: `simp`, `rw`, `exact`, `apply`, `constructor`, `linarith`, `nlinarith`, `positivity`, `omega`, `field_simp`, `ring`, using a named lemma) but it cannot plan. It PRACTISES: every round it attempts each of your practice lemmas {n} times, Lean checks every attempt, and between rounds it is fine-tuned on its own verified proofs, so it gets better at what it has practised. It has already failed the target directly many times.

Goal: get the TARGET (the last declaration in the file below) proved. It counts as proved when the prover proves the target directly, or when the prover has proved every practice lemma that your proof of the target uses.

Each round you see the practice so far and write the next round. Output exactly one ```lean4 code block containing, in order:
1. At most 6 NEW practice lemmas named `{prefix}1`, `{prefix}2`, ..., each followed by `:= by sorry`. Each must be TRUE, stated in full with every hypothesis it needs, and provable in a few short lines. Useful kinds: stepping stones of a proof of the target; smaller pieces of a lemma the prover keeps failing; easier variants or special cases that teach the Mathlib API it got wrong (see its failed attempts). A lemma may use earlier practice lemmas by name. The lemmas are inserted right before the target, after the earlier practice lemmas, so the same `variable`s, `open`s and namespaces are in scope.
2. The target with its statement unchanged and a COMPLETE proof (no `sorry`) that uses practice lemmas (old or new) by name. Keep the hard reasoning in this proof; keep each lemma small. Prefer lemmas the prover can actually prove: build on what it has proved, and replace or split what it keeps failing.
Rules that decide whether practice pays off:
- Do NOT restate the target, or a generalisation of it, as a lemma: the prover already fails it. Every lemma your proof of the target uses must be clearly easier than the target.
- The report below lists the lemmas your proof depends on and whether the prover has proved them. Concentrate on the BLOCKING ones (not proved): split each into smaller lemmas the prover can prove (read its failed attempt to see where it goes wrong), or change your proof of the target so that it avoids them. Warm-ups your proof does not use only help if they teach a technique a blocking lemma needs.
Use only names that exist (the file, the listed statements, Mathlib, the practice lemmas). No `sorry` except as the proofs of the new lemmas; no `admit`, `native_decide` or new axioms."""

REPAIR = "\n\nYour answer did not compile. Lean reported:\n{err}\nFix it. Same output format: the new practice lemmas with `:= by sorry`, then the target with its complete proof."


def parse(out, nm, prefix):
    cbs = re.findall(r"```lean4?\n(.*?)```", out or "", re.S)
    if not cbs: return [], None
    lem, asm = [], None
    for b in B.blocks(cbs[-1]):
        sd = B.split_decl(b)
        if not sd: continue
        m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if not m: continue
        if T.short(m.group(1)) == T.short(nm): asm = sd[2]
        elif m.group(1).startswith(prefix): lem.append(dict(name=m.group(1), stmt=(sd[0] + sd[1]).rstrip()))
    return lem[:6], asm


def compile_check(ctx, lemmas, stmt, asm):
    """ctx + lemmas (sorry) + target := asm. -> (invalid {lemma: err}, asm_err or "", infra?)"""
    head = ctx + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
    for l in lemmas:
        blk = l["stmt"] + " := by\n  sorry\n\n"; ranges.append((l["name"], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
    a0 = line
    if asm is not None: src += stmt + " :=" + asm.rstrip() + "\n"
    else: src += stmt + " := by\n  sorry\n"
    rc, o = B.lean(src)
    if o == "error: timeout" or o.startswith("error: ssh"): return {}, "INFRA", True
    errs = T.errors_after(o, ranges[0][1] if ranges else a0)
    bad = {n: next(e for l_, e in errs if a <= l_ <= b) for n, a, b in ranges if any(a <= l_ <= b for l_, _ in errs)}
    aerr = ""
    if asm is None: aerr = "no proof of the target in the answer"
    elif S_BANNED(asm): aerr = "banned keyword in the proof of the target"
    else:
        ae = [e for l_, e in errs if l_ >= a0]
        if ae: aerr = "; ".join(e.split(": error", 1)[-1][:300] for e in ae[:4])
        elif any(int(m.group(1)) >= a0 for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o)):
            aerr = "the proof of the target is incomplete (a tactic closed a goal with sorry)"
    if rc != 0 and not errs and not T.errors_after(o, 0): return {}, "INFRA", True
    return bad, aerr, False


def S_BANNED(p): return bool(B.S.BANNED.search(B.S.strip_comments(p)))


def fails_text(recs, k=2):
    fs = [f for r in recs for f in r.get("fails", [])][-k:]
    return "\n".join(f"Attempt:\n```lean4\n{p[:1500]}\n```\nLean: {e[:600]}" for p, e in fs)


def report(tid, x, nm, c):
    """The coach's view of A's practice so far."""
    cc = c.get(str(tid), {"lemmas": [], "asm": []}); RS = results("A", R - 1); PV = proved("A", R - 1)
    if not cc["lemmas"] and R == 1:
        f = []
        for l in open(os.path.join(B.ROOT, "runs/bp/p1/cands/bpc3_128.jsonl")):
            if f'"{x["step"]}"' in l:
                y = json.loads(l)
                if y["key"] == x["key"] and y["step"] == x["step"]:
                    f = [(cd[1] or "", w) for cd, w in zip(y["cands"], y["why"]) if cd[1]][:40:20]; break
        return ("PRACTICE SO FAR: none yet. The prover failed the target in all 128 earlier attempts. Two of them, with Lean's errors:\n" +
                "\n".join(f"Attempt:\n```lean4\n{p[:1500]}\n```\nLean: {e[:600]}" for p, e in f))
    s = ["PRACTICE SO FAR (rounds 1-%d). The practice lemmas, in this order right before the target:" % (R - 1), "```lean4"]
    for l in cc["lemmas"]:
        recs = RS.get((tid, l["name"]), []); tries = sum(r["n"] for r in recs); ok = sum(r["npass"] for r in recs)
        s.append(f"{l['stmt']} := by sorry   -- {'PROVED by the prover' if (tid, l['name']) in PV else 'NOT proved yet'} ({ok}/{tries} attempts passed; written in round {l['round']})")
    s.append("```")
    tr = RS.get((tid, TGT), []); s.append(f"The target directly: {sum(r['npass'] for r in tr)}/{sum(r['n'] for r in tr)} attempts passed.")
    if cc["asm"]:
        a = cc["asm"][-1]; deps = [l for l in cc["lemmas"] if re.search(r"\b" + re.escape(l["name"]) + r"\b", a["proof"])]
        def st(l):
            recs = RS.get((tid, l["name"]), []); return ("PROVED" if (tid, l["name"]) in PV else
                    f"NOT proved: {sum(r['npass'] for r in recs)}/{sum(r['n'] for r in recs)} attempts passed  <-- BLOCKING")
        s.append(f"Your latest valid proof of the target (round {a['round']}):\n```lean4\n{a['proof'].strip()[:2500]}\n```\nIt depends on: " +
                 ("; ".join(f"{l['name']} ({st(l)})" for l in deps) or "no practice lemma"))
    inv = [y for y in jl(f"{D}/coach.jsonl") if y["tid"] == tid and y["round"] == R - 1]
    if inv and inv[-1].get("invalid"): s.append("Lemmas of your last answer that did not compile (dropped): " + "; ".join(f"{n}: {e[:200]}" for n, e in inv[-1]["invalid"]))
    if inv and inv[-1].get("asm_err"): s.append("Your last proof of the target did not compile: " + inv[-1]["asm_err"][:400])
    un = [l for l in cc["lemmas"] if (tid, l["name"]) not in PV][-4:]
    for l in un:
        ft = fails_text(RS.get((tid, l["name"]), []), 1)
        if ft: s.append(f"A failed attempt at `{l['name']}`:\n{ft}")
    ft = fails_text(tr, 1)
    if ft: s.append(f"A failed attempt at the target:\n{ft}")
    return "\n".join(s)


if MODE == "coach":
    if os.path.exists(f"{D}/skip_coach_{R}"):        # budget: a practice-only round on the previous curriculum (no new lemmas)
        print(f"COACH SKIPPED for round {R} ({D}/skip_coach_{R} exists): practice continues on the round-{R - 1} curriculum", flush=True); sys.exit()
    c = curr(); done_A = solved("A", R - 1); TG = targets()
    def one(x):
        tid = x["tid"]
        if tid in done_A: return
        if any(y["tid"] == tid and y["round"] == R and not y.get("infra") for y in jl(f"{D}/coach.jsonl")): return
        lib, ctx, nm, stmt = tinfo(x); prefix = f"{T.short(nm)}_r{R}_"
        code = lib + ctx + "\n\n" + stmt + " := by\n  sorry"
        prompt = COACH.replace("{n}", str(N)).replace("{prefix}", prefix) + "\n\n```lean4\n" + code[-20000:] + "\n```\n\n" + report(tid, x, nm, c)
        with lock: old = list(c.get(str(tid), {"lemmas": []})["lemmas"])
        rec = dict(tid=tid, round=R, calls=0)
        hist = ""
        for call in range(2):
            o = B.opus(prompt + hist); rec["calls"] += 1
            lem, asm = parse(o, nm, prefix)
            lem = [l for l in lem if l["name"] not in {q["name"] for q in old}]
            bad, aerr, infra = compile_check(ctx, old + lem, stmt, asm)
            if infra: rec["infra"] = True; break
            good = [l for l in lem if l["name"] not in bad]
            if bad and aerr == "":                                   # the proof may lean on a dropped lemma: re-check without them
                _, aerr, infra = compile_check(ctx, old + good, stmt, asm)
            rec.update(n_new=len(lem), n_valid=len(good), invalid=[(n, e[:300]) for n, e in bad.items()], asm_err=aerr, out=o[-12000:])
            if (not bad and not aerr) or call == 1: break
            hist = "\n\nYour answer:\n" + o[-8000:] + REPAIR.format(err="\n".join([f"{n}: {e[:300]}" for n, e in bad.items()] + ([f"proof of the target: {aerr}"] if aerr else [])))
        if not rec.get("infra"):
            with lock:
                cc = c.setdefault(str(tid), {"lemmas": [], "asm": []})
                cc["lemmas"] += [dict(l, round=R) for l in good]
                if asm is not None and not aerr: cc["asm"].append(dict(round=R, proof=asm))
            save_curr(c)
        W("coach.jsonl", rec)
        print(f"coach r{R} t{tid} {x['step'][:40]}: {rec.get('n_valid')}/{rec.get('n_new')} lemmas valid, proof {'ok' if not rec.get('asm_err') else 'BAD'}"
              + (" INFRA" if rec.get("infra") else ""), flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 10)) as ex: list(ex.map(one, TG))
    print("COACH DONE", R, flush=True); sys.exit()


# ---------------------------------------------------------------- practice (prover + Lean)
if MODE == "practice":
    arm = B.arg("--arm", "A"); c = curr(); TG = targets()
    if B.arg("--shard", ""):
        si, sn = B.arg("--shard", "").split("/"); TG = [x for x in TG if x["tid"] % int(sn) == int(si)]
    servers = []
    for m in B.arg("--models", "").split(","):
        served, port = m.split("@"); B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=served); servers.append(m)
    for sv in servers:
        if not T.served(sv): print(f"ABORT: {sv} not served", flush=True); sys.exit(2)
    rr = itertools.cycle(servers); rrl = threading.Lock()
    doneR = {(x["tid"], x["item"]) for x in jl(f"{D}/res.jsonl") if x["arm"] == arm and x["round"] == R}
    sol = solved(arm, R - 1); solA = solved("A", R - 1); PVa = proved("A", R - 1); PV = proved(arm, R - 1)

    def items_for(tid):
        cc = arm_curr(arm, tid, c)
        if arm in ("A", "C"):
            if tid in solA: return []
            un = [l["name"] for l in cc["lemmas"] if (tid, l["name"]) not in PVa][::-1][:MAXACT][::-1]      # newest MAXACT unproved (by A)
            return un + [TGT]
        if arm == "B":
            if tid in sol: return []
            return [l["name"] for l in cc["lemmas"] if (tid, l["name"]) not in PV] + [TGT]
        if arm == "E":                                             # stops when it solves the target, or when A did (A then spends nothing)
            return [] if tid in sol or tid in solA else [TGT]

    def n_for(tid, item):
        if arm != "E": return N
        ca = arm_curr("A", tid, c); un = [l["name"] for l in ca["lemmas"] if (tid, l["name"]) not in PVa][::-1][:MAXACT]
        return N * (len(un) + 1)                                   # as many attempts as A spends on this target this round

    def sample(model_sv, prompt, n):
        outs = []
        jobs = [CH] * (n // CH) + ([n % CH] if n % CH else [])
        with cf.ThreadPoolExecutor(len(jobs)) as ex:
            def go(k):
                with rrl: sv = next(rr)
                return B.prover(sv, prompt, k)
            for o in ex.map(go, jobs): outs += o
        return outs

    def one(job):
        x, item = job; tid = x["tid"]
        if (tid, item) in doneR: return
        try:
            lib, ctx, nm, stmt = tinfo(x); cc = arm_curr(arm, tid, c)
            lemmas = cc["lemmas"] if arm != "E" else []
            name, st = (nm, stmt) if item == TGT else next((l["name"], l["stmt"]) for l in lemmas if l["name"] == item)
            allowed = {l["name"] for l in lemmas if (tid, l["name"]) in PV}
            ictx = item_ctx(ctx, lemmas, item, allowed); prompt = T.step_prompt(lib, ictx, name, st); n = n_for(tid, item)
            outs = sample(None, prompt, n); cands = [B.extract(o, name) for o in outs]
            if not any(o.strip() for o in outs): raise RuntimeError("INFRA: no prover output")
            uniq = list(dict.fromkeys((p or "").strip() for p in cands)); chunks = [uniq[i:i + CH] for i in range(0, len(uniq), CH)]
            with cf.ThreadPoolExecutor(max(1, len(chunks))) as ex:
                res = list(ex.map(lambda ch: B.check(dict(name=name, stmt=st), ictx, [p or None for p in ch]), chunks))
            if any(w.startswith("INFRA") for r_ in res for _, w in r_): raise RuntimeError("INFRA: " + next(w for r_ in res for _, w in r_ if w.startswith("INFRA"))[:150])
            U = dict(zip(uniq, (v for r_ in res for v in r_))); flat = [U[(p or "").strip()] for p in cands]
            good = sorted({cands[j].strip() for j, (ok, _) in enumerate(flat) if ok}, key=len)
            npass = sum(bool(ok or w == "not confirmed (enough passes)") for ok, w in flat)
            fails = [(cands[j] or "", w[:600]) for j, (ok, w) in enumerate(flat) if not ok and cands[j]][:2]
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=len(cands), npass=npass, proofs=good[:3], fails=fails)
        except Exception as e:
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=0, npass=0, proofs=[], fails=[], infra=True, why=str(e)[:200])
        if not rec.get("infra"): W("res.jsonl", rec)
        else: W("infra.jsonl", rec)
        print(f"{arm} r{R} t{tid} {item[:44]}: {rec['npass']}/{rec['n']}" + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""), flush=True)

    jobs = [(x, it) for x in TG for it in items_for(x["tid"])]
    print(f"practice {arm} r{R}: {len(jobs)} items over {len(TG)} targets, models {servers}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs))
    print("PRACTICE DONE", arm, R, flush=True); sys.exit()


# ---------------------------------------------------------------- copy (round 1: B and C are identical to A)
if MODE == "copy":
    arm = B.arg("--arm", "B"); have = {(x["tid"], x["item"]) for x in jl(f"{D}/res.jsonl") if x["arm"] == arm and x["round"] == R}
    n = 0
    for x in jl(f"{D}/res.jsonl"):
        if x["arm"] == "A" and x["round"] == R and (x["tid"], x["item"]) not in have: W("res.jsonl", dict(x, arm=arm, copied_from="A")); n += 1
    print(f"copied {n} round-{R} records from A to {arm}", flush=True); sys.exit()


# ---------------------------------------------------------------- solve (whole-target check)
def try_solve(arm, x, upto, c):
    tid = x["tid"]; lib, ctx, nm, stmt = tinfo(x); cc = arm_curr(arm, tid, c) if arm != "E" else {"lemmas": [], "asm": []}
    PV = proved(arm, upto); have = [l for l in cc["lemmas"] if (tid, l["name"]) in PV]
    attempts = [("direct", p) for p in PV.get((tid, TGT), [])[:3]] + [("assembly r%d" % a["round"], a["proof"]) for a in cc["asm"][::-1][:3]]
    for how, proof in attempts:
        if how.startswith("assembly"):
            need = [l["name"] for l in cc["lemmas"] if re.search(r"\b" + re.escape(l["name"]) + r"\b", proof)]
            if any((tid, n) not in PV for n in need): continue
        use = list(have)
        for it in range(4):
            head = ctx + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
            for l in use:
                blk = l["stmt"] + " :=" + PV[(tid, l["name"])][0].rstrip() + "\n\n"; ranges.append((l["name"], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
            a0 = line; src += stmt + " :=" + proof.rstrip() + "\n"
            rc, o = B.lean(src); errs = T.errors_after(o, head.count("\n") + 1)
            if o == "error: timeout" or o.startswith("error: ssh"): return dict(solved=False, infra=True, how=how)
            sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) > head.count("\n")]
            if rc == 0 and not errs and not sor and not o.startswith("error:"): return dict(solved=True, how=how, src=src[len(head) - 1:][-20000:])
            badl = {n for n, a, b in ranges if any(a <= l_ <= b for l_, _ in errs)}
            if not badl: break
            use = [l for l in use if l["name"] not in badl]          # a lemma proof that used an unproved lemma: drop it and retry
    return dict(solved=False, how="")


if MODE == "solve":
    arm = B.arg("--arm", "A"); c = curr(); prev = solved(arm, R - 1)
    def one(x):
        if x["tid"] in prev: return
        r = try_solve(arm, x, R, c); W("solved.jsonl", dict(arm=arm, round=R, tid=x["tid"], **r))
        if r["solved"]: print(f"SOLVED {arm} r{R} t{x['tid']} {x['step']} via {r['how']}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, targets()))
    print(f"solve {arm} r{R}: {len(solved(arm, R))} targets solved so far", flush=True); sys.exit()


# ---------------------------------------------------------------- training data
if MODE == "data":
    arm = B.arg("--arm", "A"); c = curr(); PV = proved(arm, R); out = []
    for x in targets():
        lib, ctx, nm, stmt = tinfo(x); cc = arm_curr(arm, x["tid"], c)
        for item in [l["name"] for l in cc["lemmas"]] + [TGT]:
            if (x["tid"], item) not in PV: continue
            name, st = (nm, stmt) if item == TGT else next((l["name"], l["stmt"]) for l in cc["lemmas"] if l["name"] == item)
            allowed = {l["name"] for l in cc["lemmas"] if (x["tid"], l["name"]) in PV}
            prompt = T.step_prompt(lib, item_ctx(ctx, cc["lemmas"], item, allowed), name, st)
            for p in PV[(x["tid"], item)][:3]: out.append(dict(prompt=prompt, response="```lean4\n" + st + " :=" + p.rstrip() + "\n```"))
    with open(f"{D}/data/{arm}_{R}.jsonl", "w") as f:
        for d in out: f.write(json.dumps(d) + "\n")
    print(f"data {arm} r{R}: {len(out)} training pairs", flush=True); sys.exit()


# ---------------------------------------------------------------- Opus alone on targets A solved
if MODE == "opusctrl":
    c = curr(); done = {x["tid"] for x in jl(f"{D}/opusctrl.jsonl")}
    solA = {}                                   # every target any trained/adaptive arm solved (A first, then C, then B), with that arm
    for arm_ in ("B", "C", "A"): solA.update({t: dict(v, arm=arm_) for t, v in solved(arm_, 99).items()})
    def one(x):
        tid = x["tid"]
        if tid not in solA or tid in done: return
        lib, ctx, nm, stmt = tinfo(x); rec = dict(tid=tid, step=x["step"], arm=solA[tid]["arm"], how=solA[tid]["how"])
        m = B.opus_task(dict(name=nm, stmt=stmt), ctx, lib, 2)
        if not m.get("ok"): m2 = B.opus_task(dict(name=nm, stmt=stmt), ctx, lib, 4); m = m2 if m2.get("ok") else m
        rec["direct_ok"] = bool(m.get("ok"))
        how = solA[tid]["how"]; cc = arm_curr(solA[tid]["arm"], tid, c)
        if how.startswith("assembly") or how == "direct":   # Opus proves the lemmas the winning proof uses (2 attempts each), then the same final proof
            if how == "direct":                 # the prover's own proof of the target (with proved lemmas in context), from the solved file
                sd = [B.split_decl(b_) for b_ in B.blocks(solA[tid]["src"].strip("\n")) if B.split_decl(b_)]; asm = sd[-1][2]
            else: asm = next(a["proof"] for a in cc["asm"] if "assembly r%d" % a["round"] == how)
            need = [l for l in cc["lemmas"] if re.search(r"\b" + re.escape(l["name"]) + r"\b", asm)]; prf = {}
            for l in need:
                mm = B.opus_task(dict(name=l["name"], stmt=l["stmt"]), item_ctx(ctx, cc["lemmas"], l["name"], set(prf)), lib, 2)
                if not mm.get("ok"): break
                prf[l["name"]] = mm["proof"]
            rec["opus_lemmas"] = f"{len(prf)}/{len(need)}"
            if len(prf) == len(need):
                head = ctx + "\n\n"; src = head + "".join(l["stmt"] + " :=" + prf[l["name"]].rstrip() + "\n\n" for l in need) + stmt + " :=" + asm.rstrip() + "\n"
                rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
                sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
                rec["own_ok"] = rc == 0 and not errs and not sor and not o.startswith("error:")
            else: rec["own_ok"] = False
        W("opusctrl.jsonl", rec); print("opusctrl", rec, flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, targets()))
    sys.exit()


# ---------------------------------------------------------------- report
if MODE == "audit":
    """Strict audit of every solved target, independent of `solve`: compile after the REAL file prefix (the development's own proofs),
    with only the ladder's earlier steps as `sorry`; then `#print axioms` for every declaration of the solution. A declaration may
    depend on sorryAx only if it (transitively) uses one of those earlier ladder steps; also no banned token, statements unchanged."""
    STD = {"propext", "Classical.choice", "Quot.sound"}; c = curr(); seen = set(); out = []
    def one(x):
        tid = x["tid"]; tg = next(y for y in targets() if y["tid"] == tid); Dd = run_data(tg["run"]); t = Dd["TK"][tg["key"]]
        r = Dd["L"][tg["key"]]; i = tg["idx"]; nm, stmt = r["steps"][i]; early = [n for n, _ in r["steps"][:i]]
        Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
        real = real[:m.start()] if m else real
        head = real + ("\n\n" + "\n\n".join(s_ + " := by\n  sorry" for _, s_ in r["steps"][:i]) if i else "") + "\n\n"
        src = x["src"].strip("\n"); why = []
        decls = [B.split_decl(b) for b in B.blocks(src) if B.split_decl(b)]
        names = [re.search(r"(?:theorem|lemma)\s+(\S+)", d[0]).group(1) for d in decls]
        nz = lambda q: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", q, flags=re.S)).strip()
        if names[-1] != nm or nz(decls[-1][0] + decls[-1][1]) != nz(stmt):
            why.append("target statement differs")
        cl = {l["name"]: l["stmt"] for l in arm_curr(x["arm"], tid, c)["lemmas"]}
        for n_, d in zip(names[:-1], decls[:-1]):
            if n_ not in cl: why.append(f"undeclared lemma {n_}")
            elif nz(d[0] + d[1]) != nz(cl[n_]): why.append(f"lemma {n_} statement differs")
        if B.S.BANNED.search(B.S.strip_comments(src)): why.append("banned token")
        rc, o = B.lean(head + src + "\n\n" + "".join(f"#print axioms {n_}\n" for n_ in names))
        first = head.count("\n") + 1; errs = [e.group(0) for e in re.finditer(r":(\d+):\d+: error[^\n]*", o) if int(e.group(1)) >= first]
        sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
        if o.startswith("error:"): why.append("INFRA " + o[:100])
        if errs: why.append("compile: " + errs[0][:200])
        if sor: why.append(f"{len(sor)} sorry warnings in the solution")
        axl = re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", o)
        ax = {}
        for n_, a_ in axl:                           # printed names may carry the file's namespace: key by the declared (short) name
            for m_ in names:
                if n_ == m_ or n_.endswith("." + m_): ax[m_] = {a.strip() for a in a_.split(",") if a.strip()}
        if not axl: why.append("raw: " + " | ".join(l_ for l_ in o.splitlines() if "axiom" in l_)[:300])
        taint = set(early)
        for n_, d in zip(names, decls):
            uses = {u for u in taint if re.search(r"(?<![\w.])" + re.escape(u) + r"(?![\w'])", d[2])}
            if uses: taint.add(n_)
            a_ = ax.get(n_)
            if a_ is None: why.append(f"no axioms output for {n_}"); continue
            if a_ - STD - {"sorryAx"}: why.append(f"{n_}: non-standard axioms {sorted(a_ - STD - {'sorryAx'})}")
            if "sorryAx" in a_ and n_ not in taint: why.append(f"{n_} depends on sorryAx without using an earlier ladder step (a silent sorry)")
        rec = dict(arm=x["arm"], tid=tid, round=x["round"], how=x["how"], ok=not why, why=why, sorry_via_ladder=sorted(n_ for n_ in names if n_ in taint and "sorryAx" in ax.get(n_, set())))
        W("audit.jsonl", rec); print("AUDIT", x["arm"], tid, x["how"], "ok" if not why else "FAIL " + "; ".join(why)[:300], flush=True)
    jobs = []
    for x in jl(f"{D}/solved.jsonl"):
        if x["solved"] and (x["arm"], x["tid"]) not in seen: seen.add((x["arm"], x["tid"])); jobs.append(x)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs))
    sys.exit()


if MODE == "report":
    TG = targets(); c = curr(); rounds = sorted({x["round"] for x in jl(f"{D}/res.jsonl")}) or [0]; last = rounds[-1]
    print(f"{len(TG)} targets; rounds {rounds}")
    print("| arm | " + " | ".join(f"solved by r{r}" for r in rounds) + " | lemmas proved | attempts |\n|---|" + "---|" * (len(rounds) + 2))
    for arm in "ABCE":
        rs = [len(solved(arm, r)) for r in rounds]; PV = proved(arm, last)
        nl = sum(1 for (t, it) in PV if it != TGT); att = sum(x["n"] for x in jl(f"{D}/res.jsonl") if x["arm"] == arm)
        print(f"| {arm} | " + " | ".join(map(str, rs)) + f" | {nl} | {att} |")
    sA = set(solved("A", last))
    for b in "BCE":
        sb = set(solved(b, last)); print(f"A vs {b}: only A {len(sA - sb)}, only {b} {len(sb - sA)}, both {len(sA & sb)}")
    nlem = sum(len(v["lemmas"]) for v in c.values()); nasm = sum(len(v["asm"]) for v in c.values())
    print(f"curriculum: {nlem} valid lemmas, {nasm} valid proofs of targets over {len(c)} targets")
    for tid in sorted(sA): print("  A solved", tid, TG[tid]["run"], TG[tid]["step"], solved("A", last)[tid]["how"])
    for x in jl(f"{D}/opusctrl.jsonl"): print("  Opus alone:", x)
