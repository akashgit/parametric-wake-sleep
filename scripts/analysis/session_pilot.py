"""Long-session test: does retrying stuck steps in Opus's own context hurt the rest of a long session, compared with offloading them
to the apprentices? One real Opus conversation (`claude -p --resume`, high effort, no tools) works through the main ladder steps of
one file in order. Two arms see identical task sequences and fork from the same intro turn:
  retry   : each step gets up to R rounds in the same conversation; failed attempts and Lean's errors stay in the context;
  offload : one attempt per step, forked from the last clean state; a failed attempt is dropped from the conversation, the step goes to
            the apprentices (proved iff an apprentice arm or a P1 protocol has a verified proof), and the next message says so;
  offload_proof : as offload, but the next message also shows the helper's verified proof (the knowledge comes back, the mess does not).
  side    : Opus's own retries (up to R rounds, with Lean's errors) happen in a side branch forked from the clean main state; the main
            conversation gets back only the verified proof (if any) and Opus's own <=4-line lesson note. Same attempts as retry, clean main context.
Costs: `claude -p` reports total_cost_usd cumulatively over a resumed or forked session's lineage; each call's own cost is that total
minus the parent session's total (logged to the ledger and as own_cost).
Ladders that contain a P1-cracked stuck step come first (file order), then the other ladders, until --max-steps.
Logged per Opus call (context tokens read, output tokens, cost) and per step (first-attempt success, rounds, proved).
    LEAN_REMOTE=wsp2.minic BP_SLOTS=28 OPUS_TAG=session_pilot python session_pilot.py RUN FILE [--max-steps 24] [--rounds 4]
    python session_pilot.py --report
-> runs/bp/session/calls.jsonl, runs/bp/session/steps.jsonl"""
import collections, concurrent.futures as cf, glob, json, os, subprocess, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
D = os.path.join(B.ROOT, B.arg("--out", "runs/bp/session")); os.makedirs(D, exist_ok=True); CALLS, STEPS = f"{D}/calls.jsonl", f"{D}/steps.jsonl"
CWD = "/tmp/pc/sess"; os.makedirs(CWD, exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
lock = threading.Lock(); CUM = {}          # session id -> cumulative cost reported by claude -p after its last call
INTRO = """In this one conversation we will work through a sequence of lemmas from one file of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. Each message gives new code from the file (earlier proofs elided as `sorry`; you may use every earlier statement, including the lemmas from earlier messages), sometimes statements from other files that may help (available by name), and the next lemma to prove.

Rules for every answer: no `sorry`, `admit`, `native_decide` or new axioms; do not change the statement. Output exactly one ```lean4 code block containing the lemma with its proof (the statement line(s) followed by `:= by ...` or a term).

Reply "Ready." to this message."""


LESSON = """This side exchange will now be removed from our main conversation; only your final proof (if Lean accepted one) and a short note go back.
Write that note: at most 4 short lines with the lessons from this exchange that will help with LATER lemmas of this file (e.g. Mathlib names or
signatures that differ from what you expected, tactics that fail or work in this Lean version). No proof, no code block."""


def W(path, rec):
    with lock, open(path, "a") as f: f.write(json.dumps(rec) + "\n")


if "--report" in sys.argv:
    S = jl(STEPS); C = jl(CALLS)
    for (run, fn) in sorted({(x["run"], x["file"]) for x in S}):
        print(f"\n## {run} {fn}")
        print("| arm | steps | Opus 1st try | Opus proved | proved (incl. helper) | Opus calls | output tok | context tok read | max context | cost |\n|---|---|---|---|---|---|---|---|---|---|")
        by = {}
        for arm in ("retry", "offload", "offload_proof", "side"):
            s = [x for x in S if (x["run"], x["file"], x["arm"]) == (run, fn, arm)]; c = [x for x in C if (x["run"], x["file"], x["arm"]) == (run, fn, arm)]
            by[arm] = {x["step"]: x for x in s}
            if not s: continue
            print(f"| {arm} | {len(s)} | {sum(x['first_ok'] for x in s)} | {sum(x['opus_ok'] for x in s)} | {sum(x['proved'] for x in s)} | {len(c)} | "
                  f"{sum(x['out'] for x in c) // 1000}k | {sum(x['ctx'] for x in c) // 1000}k | {max(x['ctx'] for x in c) // 1000}k | ${sum(x.get('own_cost', x['cost']) for x in c):.2f} |")
        for oa in ("offload", "offload_proof", "side"):
          com = [k for k in by.get("retry", {}) if k in by.get(oa, {})]
          if com:
            r0 = min((by["retry"][k]["i"] for k in com if by["retry"][k]["rounds"] > 1), default=10**9)   # first retry burst
            late = [k for k in com if by["retry"][k]["i"] > r0]
            b = sum(by["retry"][k]["first_ok"] and not by[oa][k]["first_ok"] for k in late)
            c_ = sum(by[oa][k]["first_ok"] and not by["retry"][k]["first_ok"] for k in late)
            print(f"retry vs {oa}: steps after the first retry burst {len(late)}; first-try success retry {sum(by['retry'][k]['first_ok'] for k in late)} vs {oa} "
                  f"{sum(by[oa][k]['first_ok'] for k in late)} (discordant: retry-only {b}, {oa}-only {c_})")
        for arm in by: print(f"context before each step (k tokens), {arm:13s}:", [by[arm][k]["ctx0"] // 1000 for k in sorted(by[arm], key=lambda k: by[arm][k]["i"])])
    sys.exit()

run, fn = sys.argv[1], sys.argv[2]; MAXS, R = B.arg("--max-steps", 24), B.arg("--rounds", 4)
rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
L = [r for r in jl(f"{rd}/teach.jsonl") if r.get("ok") and r["key"].startswith(fn + "::")]
pos = {key(t): i for i, t in enumerate(tasks)}; L.sort(key=lambda r: pos.get(r["key"], 10**9))
stuck = {(x["key"], x["step"]) for x in jl(f"{B.ROOT}/runs/bp/stuck_pool.jsonl") if x["run"] == run}
cracked = set()
for f in glob.glob(f"{B.ROOT}/runs/bp/p1/*.jsonl"):
    for x in jl(f):
        if x.get("ok") and x["run"] == run: cracked.add((x["key"], x["step"]))
AP = collections.defaultdict(list)          # (key, step) -> verified apprentice / P1 proofs
for a in ("app", "frozen", "retr"):
    for kk, d in T.solved_steps(rd, all_proofs=True, arm=a).items():
        for nm, (c, ps) in d.items(): AP[(kk, nm)] += ps
for f in glob.glob(f"{B.ROOT}/runs/bp/p1/*.jsonl"):
    for x in jl(f):
        if x.get("ok") and x["run"] == run: AP[(x["key"], x["step"])] += x["proofs"][:2]
app = {k for k, v in AP.items() if v}
L = [r for r in L if any((r["key"], nm) in cracked for nm, _ in r["steps"])] + [r for r in L if not any((r["key"], nm) in cracked for nm, _ in r["steps"])]
seq = []
for r in L:
    if len(seq) >= MAXS: break
    t = TK[r["key"]]; tp, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[r["key"]]["top"])
    for i, (nm, st) in enumerate(r["steps"]):
        pre = tp + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in r["steps"][:i]) if i else "")
        seq.append(dict(key=r["key"], step=nm, stmt=st, tp=tp, lib=lib, prefix=pre, stuck=(r["key"], nm) in stuck,
                        cracked=(r["key"], nm) in cracked, app=(r["key"], nm) in app,
                        app_proof=min(AP[(r["key"], nm)], key=len) if AP.get((r["key"], nm)) else None))
import hashlib
SEQF = f"{D}/seq_{run}_{hashlib.md5(fn.encode()).hexdigest()[:8]}.json"     # the step order is fixed at first use (P1 keeps cracking steps)
if os.path.exists(SEQF): order0 = json.load(open(SEQF))
else:
    order0 = [x["step"] for x in sorted(jl(STEPS), key=lambda x: x["i"]) if (x["run"], x["file"], x["arm"]) == (run, fn, "retry")] or [x["step"] for x in seq]
    json.dump(order0, open(SEQF, "w"))
allsteps = {}
for r in L:
    t = TK[r["key"]]; tp, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[r["key"]]["top"])
    for i, (nm, st) in enumerate(r["steps"]):
        pre = tp + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in r["steps"][:i]) if i else "")
        allsteps[nm] = dict(key=r["key"], step=nm, stmt=st, tp=tp, lib=lib, prefix=pre, stuck=(r["key"], nm) in stuck,
                            cracked=(r["key"], nm) in cracked, app=(r["key"], nm) in app,
                            app_proof=min(AP[(r["key"], nm)], key=len) if AP.get((r["key"], nm)) else None)
seq = [allsteps[nm] for nm in order0]
print(f"{run} {fn}: {len(L)} ladders, session of {len(seq)} steps ({sum(s['stuck'] for s in seq)} Opus-stuck, {sum(s['cracked'] for s in seq)} cracked in P1)", flush=True)


def call(sid, msg, fork, arm, step, rnd):
    spent, cap = B.opus_spent(); cap = min(cap, float(os.environ.get("OPUS_STOP_AT", cap)))
    if spent >= cap: print(f"OPUS BUDGET EXHAUSTED: ${spent:.2f} of ${cap:.0f}; stopping", flush=True); os._exit(3)
    cmd = ["claude", "-p", msg, "--model", "opus", "--tools", "", "--output-format", "json", "--effort", "high"] \
        + (["--resume", sid] if sid else []) + (["--fork-session"] if fork and sid else [])
    for attempt in range(2):
        try: r = subprocess.run(cmd, capture_output=True, text=True, cwd=CWD, stdin=subprocess.DEVNULL, timeout=1500)
        except subprocess.TimeoutExpired: continue
        try: j = json.loads(r.stdout)
        except ValueError: j = {}
        if j:
            u = j.get("usage") or {}; ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            tot = j.get("total_cost_usd", 0) or 0
            with lock: own = max(0.0, tot - (CUM.get(sid, 0.0) if sid else 0.0)); CUM[j.get("session_id")] = tot
            W(B.OPUS_LEDGER, dict(t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), cost=round(own, 6), effort="high",
                                  out=u.get("output_tokens", 0), cw=u.get("cache_creation_input_tokens", 0), cr=u.get("cache_read_input_tokens", 0),
                                  inp=u.get("input_tokens", 0), tag=os.environ.get("OPUS_TAG", "session_pilot")))
            W(CALLS, dict(run=run, file=fn, arm=arm, step=step, round=rnd, ctx=ctx, out=u.get("output_tokens", 0), cost=tot, own_cost=round(own, 6), sid=j.get("session_id")))
            if r.returncode == 0 and not j.get("is_error") and (j.get("result") or "").strip(): return j["result"], j["session_id"], ctx
        time.sleep(20)
    return "", None, 0


def lean(s, p):
    if p is None: return False, "no proof of the lemma found in your answer: give exactly one ```lean4 code block with the lemma and its proof"
    for _ in range(3):
        ok, err = B.check(dict(name=s["step"], stmt=s["stmt"]), s["prefix"], [p])[0]
        if err == "banned/none": return False, "the proof uses a banned token (sorry, admit, native_decide, axiom, ...)"
        if not err.startswith("INFRA"): return ok, err
        time.sleep(30)
    return False, err


def code_msg(s, shown):
    """New code since what this conversation has seen: the file prefix delta and, once per ladder theorem, its library hints."""
    parts = []
    if s["tp"].startswith(shown["tp"]) and shown["tp"]: delta = s["tp"][len(shown["tp"]):]
    else: delta = s["tp"][-24000:]
    if delta.strip(): parts.append("New code from the file:\n```lean4\n" + delta.strip("\n") + "\n```")
    if s["key"] not in shown["libs"] and s["lib"].strip(): parts.append("Statements from other files that may help:\n```lean4\n" + s["lib"][-6000:].strip("\n") + "\n```")
    parts.append("Prove:\n```lean4\n" + s["stmt"] + " := by\n  sorry\n```")
    return "\n\n".join(parts), dict(tp=s["tp"], libs=shown["libs"] | {s["key"]})


def session(arm, intro):
    sid, shown, notes = intro, dict(tp="", libs=frozenset()), ""
    for i, s in enumerate(seq):
        body, shown2 = code_msg(s, shown); msg = notes + body
        out, sid2, ctx0 = call(sid, msg, arm != "retry" or i == 0, arm, s["step"], 1)
        ok, err = lean(s, B.extract(out, s["step"])); rounds = 1
        if arm == "retry":
            sid, shown = sid2 or sid, shown2
            while not ok and rounds < R and sid2:
                out, sid2, _ = call(sid, f"Lean reported:\n{(err or 'no proof found in your answer')[:3000]}\nFix it.", False, arm, s["step"], rounds + 1)
                sid = sid2 or sid; ok, err = lean(s, B.extract(out, s["step"])); rounds += 1
            notes = "" if ok else f"(`{s['step']}` is still unproved after {rounds} attempts; we move on. Its statement stays available.)\n\n"
            proved = ok
        elif arm == "side":
            bsid, proof = sid2, B.extract(out, s["step"])
            while not ok and rounds < R and bsid:             # retries live in a side branch forked from the clean main state
                out, b2, _ = call(bsid, f"Lean reported:\n{(err or 'no proof found in your answer')[:3000]}\nFix it.", False, arm, s["step"], rounds + 1)
                bsid = b2 or bsid; proof = B.extract(out, s["step"]); ok, err = lean(s, proof); rounds += 1
            if ok and rounds == 1: sid, shown, notes = sid2, shown2, ""
            else:                                              # only the verified proof and a short lesson return to the main conversation
                les = (call(bsid, LESSON, False, arm, s["step"], 0)[0] if bsid else "").strip()[:1500]
                notes += (f"(You proved `{s['step']}` in a side conversation after {rounds} attempts:\n```lean4\n{s['stmt']} :={proof.rstrip()}\n```\n" if ok
                          else f"(`{s['step']}` is still unproved after {rounds} attempts in a side conversation; we move on. Its statement stays available.\n") \
                         + (f"Your notes from that side conversation:\n{les}\n" if les else "") + ")\n\n"
            proved = ok
        else:
            if ok: sid, shown, notes = sid2, shown2, ""
            elif s["app"] and arm == "offload_proof":
                notes += f"(A helper proved `{s['step']}`:\n```lean4\n{s['stmt']} :={s['app_proof'].rstrip()}\n```)\n\n"
            else: notes += f"(A helper proved `{s['step']}` separately; you may use it.)\n\n" if s["app"] else f"(`{s['step']}` is left for later; its statement stays available.)\n\n"
            proved = ok or s["app"]
        W(STEPS, dict(run=run, file=fn, arm=arm, i=i, step=s["step"], key=s["key"], stuck=s["stuck"], cracked=s["cracked"], app=s["app"],
                      first_ok=ok and rounds == 1, opus_ok=ok, rounds=rounds, proved=proved, ctx0=ctx0, err=(err or "")[:200]))
        print(arm, i, s["step"], "stuck" if s["stuck"] else "", "ok" if ok else "FAIL", f"rounds {rounds}", f"ctx {ctx0 // 1000}k", flush=True)


if "--dry" in sys.argv:
    shown = dict(tp="", libs=frozenset())
    for i, x in enumerate(seq):
        body, shown = code_msg(x, shown)
        print(i, x["step"], "STUCK" if x["stuck"] else "", "CRACKED" if x["cracked"] else "", "app" if x["app"] else "", len(body), "chars")
    sys.exit()
_, intro, _ = call(None, INTRO, False, "intro", "intro", 0)
print("intro session", intro, flush=True)
ARMS = B.arg("--arms", "retry,offload,offload_proof").split(",")
with cf.ThreadPoolExecutor(len(ARMS)) as ex: list(ex.map(lambda a: session(a, intro), ARMS))
