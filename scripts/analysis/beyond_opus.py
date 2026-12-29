"""E8: are the system's theorems really beyond Opus alone? For every target some arm proved (strict audit), two stronger controls:
  (a) more retries: Opus alone, 4 MORE rounds with Lean feedback in a fresh conversation (on top of the 2 baseline + 2 of E2 = up to
      8 rounds in total), unless Opus alone already proved it in E2;
  (b) Opus with its own decomposition: Opus proves every step of the SAME ladder the system used (2 rounds each, the E6 procedure,
      cached in RUN/opus_steps.jsonl), then the ladder is assembled with Opus's step proofs only (no apprentice proofs, no sub-ladders).
A theorem counts as beyond Opus only if E2, (a) and (b) all fail.
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 OPUS_TAG=RUN_beyond python beyond_opus.py RUN [--par 4]   -> RUN/beyond_opus.jsonl
    python beyond_opus.py RUN --report"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run); out = f"{rd}/beyond_opus.jsonl"; OS = f"{rd}/opus_steps.jsonl"
tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
AU = {(x["arm"], x["key"]): x["ok"] for x in jl(f"{rd}/audit_system.jsonl") if not x.get("infra")}
SYS = {}
for a, f in (("app", "system.jsonl"), ("frozen", "system_frozen.jsonl"), ("retr", "system_retr.jsonl")):
    for x in jl(f"{rd}/{f}"):
        if x["ok"] and AU.get((a, x["key"])): SYS.setdefault(x["key"], set()).add(a)
E2 = {x["key"]: x for x in jl(f"{rd}/opus_more.jsonl") if not str(x.get("why", "")).startswith(("INFRA", "EXC"))}
e2ok = lambda k: str(E2.get(k, {}).get("ok")) == "True" and AU.get(("opus2", k))
done = {x["key"]: x for x in jl(out) if not x.get("infra")}

if "--report" in sys.argv:
    n = len(SYS); rows = []
    for k, arms in sorted(SYS.items()):
        d = done.get(k, {}); a = "solved" if e2ok(k) else ("solved" if d.get("more_ok") else ("failed" if "more_ok" in d else "?"))
        b = "solved" if d.get("ladder_ok") else ("failed" if "ladder_ok" in d else "?")
        beyond = a == "failed" and b == "failed" and k in E2
        rows.append(beyond); print(f"{run} {TK[k]['name'][:45]:45s} arms={''.join(sorted(x[0] for x in arms)):3s} E2={'solved' if e2ok(k) else ('failed' if k in E2 else '?'):6s} more-retries={a:6s} own-ladder={b:6s} {'BEYOND OPUS' if beyond else ''}")
    print(f"{run}: {sum(rows)} of {n} system theorems beyond every Opus-alone control")
    sys.exit()

lock = threading.Lock(); OPC = {(x["key"], x["step"]): x for x in jl(OS) if not str(x.get("why", "")).startswith("INFRA")}


def opus_step(k, i):
    r = L[k]; nm, stmt = r["steps"][i]
    if (k, nm) in OPC: return OPC[(k, nm)]
    t = TK[k]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"])
    ctx = prefix + ("\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in r["steps"][:i]) if i else "")
    try: res = B.opus_task(dict(name=nm, stmt=stmt), ctx, lib, 2)
    except Exception as e: res = dict(ok=False, why=f"INFRA EXC {e}")
    rec = dict(key=k, step=nm, idx=i, ok=bool(res.get("ok")), rounds=res.get("rounds"), proof=res.get("proof"), why=str(res.get("why", ""))[:300], src="beyond")
    with lock:
        with open(OS, "a") as f: f.write(json.dumps(rec) + "\n")
        OPC[(k, nm)] = rec
    return rec


def one(k):
    t = TK[k]; prefix, lib = B.context(t, tasks, order); rec = dict(key=k, name=t["name"], arms=sorted(SYS[k]))
    if not e2ok(k):           # (a) four more rounds of Opus alone
        try: m = B.opus_task(t, prefix, lib, 4)
        except Exception as e: m = dict(ok=False, why=f"INFRA EXC {e}")
        rec.update(more_ok=bool(m.get("ok")), more_rounds=m.get("rounds"), more_proof=m.get("proof"), more_why=str(m.get("why", ""))[:300])
        if str(m.get("why", "")).startswith(("INFRA", "EXC")): rec["infra"] = True
    r = L[k]; steps = [opus_step(k, i) for i in range(len(r["steps"]))]      # (b) Opus proves its own ladder
    rec["ladder_steps_ok"] = sum(s["ok"] for s in steps); rec["ladder_steps"] = len(steps)
    if all(s["ok"] for s in steps):
        tp, _ = T.context(t, tasks, order)
        src, first = T.ladder_src(tp, r["steps"], t, r["assembly"], {s["step"]: s["proof"] for s in steps})
        rc, o = B.lean(src); errs = T.errors_after(o, first)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        rec["ladder_ok"] = rc == 0 and not errs and not sor and not o.startswith("error:")
        if not rec["ladder_ok"] and not errs and (o.startswith("error:") or rc != 0): rec["infra"] = True
        rec["ladder_why"] = "" if rec["ladder_ok"] else (errs[0][1][:300] if errs else o[-200:])
    else: rec["ladder_ok"] = False; rec["ladder_why"] = f"Opus proved {rec['ladder_steps_ok']} of {len(steps)} steps"
    with lock:
        with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
        print(t["name"], "more-retries", rec.get("more_ok", "E2-solved"), "| own ladder", rec["ladder_ok"], rec["ladder_why"][:80], flush=True)


todo = [k for k in SYS if k not in done]
print(f"{run}: {len(SYS)} system theorems (strict), {len(todo)} to check", flush=True)
with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, todo))
