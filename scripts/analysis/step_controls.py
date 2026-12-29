"""Step-level Opus controls for every Opus-stuck step cracked in P1 (runs/bp/p1/TAG.jsonl, ok), whether or not its ladder completes.
"Opus-stuck" in the pool means Opus failed the step with 2 rounds of Lean feedback, which is soft (the first P2 theorem's step fell
to 4 more rounds). Per cracked step, cheapest decisive first:
  (b) Opus on the step again, 4 more rounds in a fresh conversation (6 in total);
  (c) only if (b) fails: Opus proves every teach2 sub-step (2 rounds each, stop at the first failure), then the sub-ladder is assembled.
A cracked step is beyond Opus if (b) fails and (c) does not succeed. Step results already in runs/bp/p2/controls.jsonl are reused.
    LEAN_REMOTE=wsp2.minic BP_SLOTS=28 OPUS_TAG=step_controls python step_controls.py [--par 2] [--max N]  -> runs/bp/p2/step_controls.jsonl
    python step_controls.py --report     (per step and per protocol: cracked, cracked beyond Opus; banned-token scan of P1 proofs)"""
import concurrent.futures as cf, glob, json, os, re, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
P1 = os.path.join(B.ROOT, "runs/bp/p1"); P2 = os.path.join(B.ROOT, "runs/bp/p2"); OUT = f"{P2}/step_controls.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
BANNED = re.compile(r"\b(sorry|admit|axiom|native_decide|implemented_by|extern|skipKernelTC|decide\s*\+\s*kernel|ofReduceBool)\b")
INFRA = lambda w: str(w).startswith(("INFRA", "EXC"))

CR = {}                                                    # (run, key, step) -> {tag: record}
for f in sorted(glob.glob(f"{P1}/*.jsonl")):
    tag = os.path.basename(f)[:-6]
    if tag.startswith("smoke"): continue
    for x in jl(f):
        if x.get("ok"): CR.setdefault((x["run"], x["key"], x["step"]), {})[tag] = x
done = {}
for x in jl(f"{P2}/controls.jsonl"):                        # reuse theorem-level (b)/(c) results
    if x.get("infra"): continue
    for nm, v in x.get("steps", {}).items(): done[(x["run"], x["key"], nm)] = dict(v, run=x["run"], key=x["key"], step=nm, src="p2_controls")
for x in jl(OUT):
    if not x.get("infra"): done[(x["run"], x["key"], x["step"])] = x

if "--report" in sys.argv:
    tags = sorted({t for v in CR.values() for t in v}); per = {t: [0, 0, 0] for t in tags}; nb = 0
    print("| step | cracked by | (b) Opus +4 rounds | (c) Opus sub-ladder | beyond Opus |\n|---|---|---|---|---|")
    for s in sorted(CR):
        c = done.get(s); beyond = None if c is None else (c.get("more_ok") is False and c.get("sub_ok") is not True)
        bad = [t for t, x in CR[s].items() if any(BANNED.search(p or "") for p in x.get("proofs", [])[:1])]
        nb += bool(beyond)
        for t in CR[s]: per[t][0] += 1; per[t][1] += c is not None; per[t][2] += bool(beyond)
        print(f"| {s[0]} {s[2][:44]} | {','.join(sorted(CR[s]))} | {None if c is None else c.get('more_ok')} | "
              f"{None if c is None else c.get('sub_ok')} | {'—' if beyond is None else ('**yes**' if beyond else 'no')}"
              + (f" BANNED TOKEN in {bad}" if bad else "") + " |")
    print(f"\n{nb} of {len(CR)} cracked stuck steps are beyond Opus ((b) and (c) fail); {sum(s in done for s in CR)} controlled")
    print("\n| protocol | cracked | controlled | beyond Opus |\n|---|---|---|---|")
    for t, (a, b, c) in sorted(per.items(), key=lambda kv: -kv[1][2]): print(f"| {t} | {a} | {b} | {c} |")
    sys.exit()

lock = threading.Lock(); RUNS = {}; RLOCK = threading.Lock()
def rdata(run):
    with RLOCK:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
            RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                             L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")},
                             T2={(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")})
        return RUNS[run]


def task(fn, *a):
    try: return fn(*a)
    except Exception as e: return dict(ok=False, why=f"INFRA EXC {e}")


def hist_chars(m):
    """Characters of failure history Opus carries into its next round: every failed proof plus Lean's errors (minimal; an agent
    that keeps its own reasoning carries the output tokens as well)."""
    return sum(len(a.get("proof") or "") + len(a.get("err") or "") for a in m.get("att") or [])


def one(s):
    run, k, nm = s; D = rdata(run); t = D["TK"][k]; r = D["L"][k]
    tp, _ = T.context(t, D["tasks"], D["order"]); lib = T.libtext(D["I"], D["fb"][k]["top"])
    names = [n for n, _ in r["steps"]]; i = names.index(nm); stmt = r["steps"][i][1]; pre = r["steps"][:i]
    ctx = tp + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in pre) if pre else "")
    m = task(B.opus_task, dict(name=nm, stmt=stmt), ctx, lib, 4)
    v = dict(run=run, key=k, step=nm, more_ok=bool(m.get("ok")), more_proof=m.get("proof"), more_why=str(m.get("why", ""))[:200],
             infra=INFRA(m.get("why", "")), more_rounds=m.get("rounds"), more_use=m.get("use"), more_hist=hist_chars(m), sub_use=[])
    print(nm, "(b) Opus 4 more rounds:", v["more_ok"], flush=True)
    if not v["more_ok"] and not v["infra"]:
        s2 = D["T2"].get((k, nm)); sp = {}
        if s2:
            for j, (sn, ss) in enumerate(s2["steps"]):
                c2 = ctx + ("\n\n" + "\n\n".join(q + " := by\n  sorry" for _, q in s2["steps"][:j]) if j else "")
                m2 = task(B.opus_task, dict(name=sn, stmt=ss), c2, lib, 2)
                v["sub_use"] += [u for u in (m2.get("use") or []) if u]
                print(nm, f"(c) Opus on sub-step {j + 1}/{len(s2['steps'])}:", bool(m2.get("ok")), flush=True)
                if INFRA(m2.get("why", "")): v["infra"] = True; break
                if not m2.get("ok"): v["sub_ok"] = False; v["sub_why"] = f"Opus failed sub-step {sn}: " + str(m2.get("why", ""))[:150]; break
                sp[sn] = m2["proof"]
            else:
                src, first = T.ladder_src(ctx, s2["steps"], dict(name=nm, stmt=stmt), s2["assembly"], sp)
                rc, o = B.lean(src); errs = T.errors_after(o, first)
                sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
                v["sub_ok"] = rc == 0 and not errs and not sor and not o.startswith("error:"); v["sub_proofs"] = sp
                if not v["sub_ok"]: v["sub_why"] = errs[0][1][:200] if errs else o[-200:]
        else: v["sub_ok"] = None
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(v) + "\n")
        print(run, nm, "more", v["more_ok"], "sub", v.get("sub_ok"), "INFRA" if v["infra"] else "", flush=True)


todo = [s for s in sorted(CR) if s not in done][:B.arg("--max", 10**6)]
print(f"{len(CR)} cracked stuck steps, {len(todo)} to control", flush=True)
with cf.ThreadPoolExecutor(B.arg("--par", 2)) as ex: list(ex.map(one, todo))
