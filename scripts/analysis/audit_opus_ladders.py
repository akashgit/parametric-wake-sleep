"""After bug 11 (sorry accepted, STATE.md §0): re-check with the fixed checker
  (a) every Opus baseline success in opus.jsonl (same check as the baseline: elided prefix, bpwake.check), and
  (b) every valid ladder (teach.jsonl) and sub-ladder (teach2.jsonl): bpteach.validate now also rejects an assembly whose own
      proof is closed by `sorry` (e.g. `apply?`), which can never assemble.
    LEAN_REMOTE=... python audit_opus_ladders.py RUN [--par 6] [--skip-opus]   -> RUN/audit_opus.jsonl, RUN/audit_ladders.jsonl"""
import concurrent.futures as cf, json, os, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
rd = os.path.join(B.ROOT, "runs/bp", sys.argv[1]); tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
lock = threading.Lock(); par = B.arg("--par", 6)


def write(f, rec, tag):
    with lock:
        with open(f"{rd}/{f}", "a") as fh: fh.write(json.dumps(rec) + "\n")
        print(tag, rec.get("name") or rec.get("step"), "ok" if rec["ok"] else "FAIL " + rec.get("why", "")[:150], flush=True)


if "--skip-opus" not in sys.argv:
    done = {x["key"] for x in map(json.loads, open(f"{rd}/audit_opus.jsonl")) if not x["infra"]} if os.path.exists(f"{rd}/audit_opus.jsonl") else set()
    O = [r for r in map(json.loads, open(f"{rd}/opus.jsonl")) if r["ok"] and r["key"] not in done and r["key"] in TK]
    print(f"opus: {len(O)} successes to re-check", flush=True)
    def one_o(r):
        t = TK[r["key"]]; prefix, _ = B.context(t, tasks, order)
        for attempt in range(3):
            ok, why = B.check(t, prefix, [r["proof"]])[0]
            if not (why.startswith("INFRA") or "killed?" in why): break
        write("audit_opus.jsonl", dict(key=r["key"], name=t["name"], ok=ok, infra=why.startswith("INFRA") or "killed?" in why, why=why[:300]), "opus")
    with cf.ThreadPoolExecutor(par) as ex: list(ex.map(one_o, O))

done = {(x["key"], x["step"]) for x in map(json.loads, open(f"{rd}/audit_ladders.jsonl")) if not x["infra"]} if os.path.exists(f"{rd}/audit_ladders.jsonl") else set()
L = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")}
jobs = [("ladder", r, None) for r in L.values() if (r["key"], None) not in done]
if os.path.exists(f"{rd}/teach2.jsonl"):
    jobs += [("sub", L[s2["key"]], s2) for s2 in map(json.loads, open(f"{rd}/teach2.jsonl")) if s2.get("ok") and s2["key"] in L and (s2["key"], s2["step"]) not in done]
print(f"ladders: {len(jobs)} to re-validate", flush=True)


def one_l(job):
    kind, r, s2 = job; t = TK[r["key"]]; prefix, _ = T.context(t, tasks, order)
    if kind == "ladder": ctx, steps, st, asm, step = prefix, r["steps"], t, r["assembly"], None
    else:
        i = [nm for nm, _ in r["steps"]].index(s2["step"])
        ctx = prefix + ("\n\n" + "\n\n".join(x + " := by\n  sorry" for _, x in r["steps"][:i]) if i else "")
        steps, st, asm, step = s2["steps"], dict(name=s2["step"], stmt=r["steps"][i][1]), s2["assembly"], s2["step"]
    for attempt in range(3):
        ok, why = T.validate(ctx, steps, st, asm)
        if not (why.startswith("INFRA") or "killed?" in why): break
    write("audit_ladders.jsonl", dict(key=r["key"], step=step, name=t["name"], ok=ok, infra=why.startswith("INFRA") or "killed?" in why, why=why[:300]), kind)


with cf.ThreadPoolExecutor(par) as ex: list(ex.map(one_l, jobs))
print("DONE", flush=True)
