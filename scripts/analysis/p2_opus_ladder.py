"""Decide whether an assembled stuck-ladder theorem (runs/bp/p2/assembled.jsonl) is beyond Opus's OWN ladder: Opus attempts every
ladder step it never attempted (the small provers proved them), with the same protocol as its original step attempts (2 attempts:
first try + one fix from Lean's errors), then 4 more attempts in a fresh conversation if those fail. Steps Opus already proved
(opus_steps.jsonl) or proved in the step controls (controls.jsonl / step_controls.jsonl) are reused. If Opus has a proof of every
step, the ladder is assembled with Opus's proofs only (the assembly proof is Opus's own, from the ladder).
    LEAN_REMOTE=wsp2.minic BP_SLOTS=28 OPUS_TAG=p2_opus_ladder python p2_opus_ladder.py [--par 3]  -> runs/bp/p2/opus_ladder.jsonl"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
P2 = os.path.join(B.ROOT, "runs/bp/p2"); OUT = f"{P2}/opus_ladder.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
A = [x for x in jl(f"{P2}/assembled.jsonl") if x.get("ok")]
done = {x["key"] for x in jl(OUT) if not x.get("infra")}
CTRL = {}
for x in jl(f"{P2}/controls.jsonl"):
    for nm, v in x.get("steps", {}).items():
        if v.get("more_ok"): CTRL[(x["key"], nm)] = v["more_proof"]
for x in jl(f"{P2}/step_controls.jsonl"):
    if x.get("more_ok"): CTRL[(x["key"], x["step"])] = x["more_proof"]
lock = threading.Lock()


def task(*a):
    try: return B.opus_task(*a)
    except Exception as e: return dict(ok=False, why=f"INFRA EXC {e}")


def one(x):
    run = x["run"]; k = x["key"]; rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
    t = {key(q): q for q in tasks}[k]; r = {q["key"]: q for q in jl(f"{rd}/teach.jsonl") if q.get("ok")}[k]
    O = {}
    for o in jl(f"{rd}/opus_steps.jsonl"):
        if o["key"] == k and o.get("ok") and o.get("proof"): O.setdefault(o["step"], o["proof"])
    tp, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"]); proofs, log = {}, {}
    for i, (nm, st) in enumerate(r["steps"]):
        if nm in O: proofs[nm] = O[nm]; log[nm] = "Opus proved it originally"; continue
        if (k, nm) in CTRL: proofs[nm] = CTRL[(k, nm)]; log[nm] = "Opus proved it in the step control (4 more attempts)"; continue
        ctx = tp + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in r["steps"][:i]) if i else "")
        m = task(dict(name=nm, stmt=st), ctx, lib, 2); how = f"new: {m.get('rounds')} of 2 attempts"
        if not m.get("ok") and not str(m.get("why", "")).startswith(("INFRA", "EXC")):
            m = task(dict(name=nm, stmt=st), ctx, lib, 4); how = f"new: failed 2, then {'proved' if m.get('ok') else 'failed'} in {m.get('rounds')} of 4 more"
        print(t["name"], nm, how, flush=True)
        if str(m.get("why", "")).startswith(("INFRA", "EXC")): log[nm] = "INFRA"; continue
        log[nm] = how
        if m.get("ok"): proofs[nm] = m["proof"]
    rec = dict(key=k, run=run, name=t["name"], steps=log, n_steps=len(r["steps"]), opus_proved=len(proofs), infra=any(v == "INFRA" for v in log.values()))
    if len(proofs) == len(r["steps"]):
        src, first = T.ladder_src(tp, r["steps"], t, r["assembly"], proofs)
        rc, o = B.lean(src); errs = T.errors_after(o, first)
        sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
        rec["assembled_ok"] = rc == 0 and not errs and not sor and not o.startswith("error:")
        if not rec["assembled_ok"]: rec["why"] = errs[0][1][:300] if errs else o[-300:]
    else: rec["assembled_ok"] = False; rec["why"] = "Opus could not prove every step"
    print(run, t["name"], f"Opus proved {len(proofs)}/{len(r['steps'])} steps; own-ladder assembly ok = {rec['assembled_ok']}", flush=True)
    with lock, open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")


todo = [x for x in A if x["key"] not in done]
print(f"{len(A)} assembled theorems, {len(todo)} to decide", flush=True)
with cf.ThreadPoolExecutor(B.arg("--par", 3)) as ex: list(ex.map(one, todo))
