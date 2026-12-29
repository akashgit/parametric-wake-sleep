"""P2 Opus controls for every assembled stuck-ladder theorem (runs/bp/p2/assembled.jsonl, ok). Opus's own ladder failed by
construction (Opus failed each stuck step with 2 rounds of Lean feedback). Stronger controls:
  (a) Opus alone on the theorem, up to 8 rounds in total: 4 more rounds in a fresh conversation if E2 (opus_more.jsonl, 2 more) failed,
      6 more if E2 was never run (same as E8);
  (b) Opus on each cracked stuck step again: 4 more rounds in a fresh conversation (6 in total);
  (c) Opus's own two-level decomposition: for a stuck step with a teach2 sub-ladder, Opus proves every sub-step (2 rounds each),
      then the sub-ladder is assembled with Opus's sub-step proofs only.
The theorem is beyond Opus only if (a) fails, and for some stuck step both (b) and (c) fail. Opus successes need the strict audit too.
    LEAN_REMOTE=wsp5.minic BP_SLOTS=72 OPUS_TAG=p2_controls python p2_controls.py [--par 4]  -> runs/bp/p2/controls.jsonl
    python p2_controls.py --report"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
P2 = os.path.join(B.ROOT, "runs/bp/p2"); OUT = f"{P2}/controls.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
A = {x["key"]: x for x in jl(f"{P2}/assembled.jsonl") if x.get("ok")}
AU = {}
for run in {x["run"] for x in A.values()}:
    for x in jl(f"{B.ROOT}/runs/bp/{run}/audit_system.jsonl"):
        if x["arm"] == "p2" and not x.get("infra"): AU[x["key"]] = x["ok"]
done = {x["key"]: x for x in jl(OUT) if not x.get("infra")}

if "--report" in sys.argv:
    n = 0
    for k, x in sorted(A.items()):
        c = done.get(k, {}); st = c.get("steps", {})
        step_beyond = [s for s, v in st.items() if v.get("more_ok") is False and v.get("sub_ok") is not True]
        beyond = bool(AU.get(k)) and c.get("alone_ok") is False and bool(step_beyond)
        n += bool(beyond)
        print(f"{x['run']} {x['name'][:42]:42s} audit={AU.get(k)} alone8={c.get('alone_ok')} "
              + " ".join(f"{s.split('_step')[-1]}:more={v.get('more_ok')},sub={v.get('sub_ok')}" for s, v in st.items())
              + ("  BEYOND OPUS" if beyond else ""))
    print(f"{n} of {len(A)} assembled stuck-ladder theorems are beyond every Opus control (and pass the strict audit)")
    sys.exit()

lock = threading.Lock(); RUNS = {}
def rdata(run):
    if run not in RUNS:
        rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
        RUNS[run] = dict(rd=rd, tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                         L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")},
                         T2={(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")},
                         E2={x["key"]: x for x in jl(f"{rd}/opus_more.jsonl") if not str(x.get("why", "")).startswith(("INFRA", "EXC"))})
    return RUNS[run]


def task(fn, *a):
    try: return fn(*a)
    except Exception as e: return dict(ok=False, why=f"INFRA EXC {e}")


def step_more(k, D, t, r, nm, lib, tp):
    names = [n for n, _ in r["steps"]]; i = names.index(nm); stmt = r["steps"][i][1]; pre = r["steps"][:i]
    ctx = tp + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in pre) if pre else "")
    return ctx, stmt, task(B.opus_task, dict(name=nm, stmt=stmt), ctx, lib, 4)


def one(k):
    """Cheapest decisive control first: (b) on every stuck step; (c) only for steps that survive (b); (a) only if some step survives
    both. A theorem whose every stuck step falls to (b) or (c) is not beyond Opus, and the remaining controls are skipped."""
    x = A[k]; D = rdata(x["run"]); t = D["TK"][k]; r = D["L"][k]; rec = dict(key=k, run=x["run"], name=t["name"], steps={})
    tp, _ = T.context(t, D["tasks"], D["order"]); lib = T.libtext(D["I"], D["fb"][k]["top"]); survivors = []
    for nm in x["stuck_steps"]:
        ctx, stmt, m = step_more(k, D, t, r, nm, lib, tp); v = dict(more_ok=bool(m.get("ok")), more_proof=m.get("proof"), more_why=str(m.get("why", ""))[:200])
        if str(m.get("why", "")).startswith(("INFRA", "EXC")): rec["infra"] = True
        print(t["name"], nm, "(b) Opus 4 more rounds on the step:", v["more_ok"], flush=True)
        if not v["more_ok"]:
            s2 = D["T2"].get((k, nm)); sp = {}
            if s2:
                for j, (sn, ss) in enumerate(s2["steps"]):
                    c2 = ctx + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in s2["steps"][:j]) if j else "")
                    m2 = task(B.opus_task, dict(name=sn, stmt=ss), c2, lib, 2)
                    print(t["name"], nm, f"(c) Opus on sub-step {j + 1}/{len(s2['steps'])}:", bool(m2.get("ok")), flush=True)
                    if not m2.get("ok"): v["sub_ok"] = False; v["sub_why"] = f"Opus failed sub-step {sn}: " + str(m2.get("why", ""))[:150]; break
                    sp[sn] = m2["proof"]
                else:
                    src, first = T.ladder_src(ctx, s2["steps"], dict(name=nm, stmt=stmt), s2["assembly"], sp)
                    rc, o = B.lean(src); errs = T.errors_after(o, first)
                    sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
                    v["sub_ok"] = rc == 0 and not errs and not sor and not o.startswith("error:"); v["sub_proofs"] = sp
                    if not v["sub_ok"]: v["sub_why"] = errs[0][1][:200] if errs else o[-200:]
            else: v["sub_ok"] = None
            if not v.get("sub_ok"): survivors.append(nm)
        rec["steps"][nm] = v
    if survivors:                                                                                       # (a) only now
        e2 = D["E2"].get(k)
        if e2 and str(e2.get("ok")) == "True": rec["alone_ok"] = True; rec["alone_note"] = "E2 solved"
        else:
            prefix, lb = B.context(t, D["tasks"], D["order"]); m = task(B.opus_task, t, prefix, lb, 4 if e2 else 6)
            rec.update(alone_ok=bool(m.get("ok")), alone_rounds=m.get("rounds"), alone_proof=m.get("proof"), alone_why=str(m.get("why", ""))[:300])
            if str(m.get("why", "")).startswith(("INFRA", "EXC")): rec["infra"] = True
        print(t["name"], "(a) Opus alone up to 8 rounds:", rec.get("alone_ok"), flush=True)
    else: rec["alone_note"] = "skipped: every stuck step falls to (b) or (c)"
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(x["run"], t["name"], "alone8", rec.get("alone_ok"), {s: (v.get("more_ok"), v.get("sub_ok")) for s, v in rec["steps"].items()}, flush=True)


todo = [k for k in A if k not in done]
print(f"{len(A)} assembled stuck-ladder theorems, {len(todo)} to control", flush=True)
with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, todo))
