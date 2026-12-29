"""E6: could the teacher prove the ladder steps itself? Opus (same brief, 2 rounds with Lean feedback, as the Opus-alone baseline)
on a fixed random sample of main ladder steps that the untrained apprentice did NOT prove in cycle 0 (seed 0, K per set).
The same steps' fate in the practice arms is read from steps.jsonl afterwards (paired: Opus vs trained / frozen / retrieval).
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 OPUS_TAG=RUN_opus_steps python opus_steps.py RUN [--k 30] [--par 6]  -> RUN/opus_steps.jsonl
    python opus_steps.py RUN --compare      (paired table against the arms' solved sets so far)"""
import concurrent.futures as cf, json, os, random, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run); out = f"{rd}/opus_steps.jsonl"
tasks, order, I, fb, key, targets = T.load(rd); TK = {key(t): t for t in tasks}
L = [r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r.get("ok")]
recs = [json.loads(l) for l in open(f"{rd}/steps.jsonl")]
solved0 = {(r["key"], r["step"]) for r in recs if r["cycle"] == 0 and r["ok"]}
cand = sorted((r["key"], i) for r in L for i, (nm, _) in enumerate(r["steps"]) if (r["key"], nm) not in solved0)
sample = random.Random(0).sample(cand, min(B.arg("--k", 30), len(cand)))
LD = {r["key"]: r for r in L}

if "--compare" in sys.argv:
    E = {(x["key"], x["step"]): x for x in map(json.loads, open(out)) if not str(x.get("why", "")).startswith("INFRA")}
    arms = {"trained": lambda c: 0 < c < 100, "frozen": lambda c: 100 < c < 200, "retrieval": lambda c: 200 < c < 300}
    S = {a: {(r["key"], r["step"]) for r in recs if r["ok"] and f(r["cycle"])} for a, f in arms.items()}
    o = {k for k, x in E.items() if x["ok"]}
    print(f"{run}: {len(E)} hard steps (unproved by the untrained apprentice in cycle 0); Opus proves {len(o)}")
    for a, s in S.items():
        s = s & set(E); print(f"  {a}: proves {len(s)}; only-Opus {len(o - s)}, only-{a} {len(s - o)}, both {len(o & s)}")
    sys.exit()

done = {(x["key"], x["step"]) for x in map(json.loads, open(out)) if not str(x.get("why", "")).startswith("INFRA")} if os.path.exists(out) else set()
lock = threading.Lock()


def one(ki):
    k, i = ki; r = LD[k]; nm, stmt = r["steps"][i]
    if (k, nm) in done: return
    t = TK[k]; prefix, _ = T.context(t, tasks, order); lib = T.libtext(I, fb[k]["top"])
    ctx = prefix + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in r["steps"][:i]) if i else "")
    try: res = B.opus_task(dict(name=nm, stmt=stmt), ctx, lib, 2)
    except Exception as e: res = dict(ok=False, why=f"INFRA EXC {e}")
    rec = dict(key=k, step=nm, idx=i, ok=bool(res.get("ok")), rounds=res.get("rounds"), proof=res.get("proof"), why=str(res.get("why", ""))[:300])
    with lock:
        with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
        print(nm, "OPUS OK" if rec["ok"] else "failed " + rec["why"][:100], flush=True)


print(f"{run}: {len(cand)} steps unproved in cycle 0; sample {len(sample)}, {len(done)} done", flush=True)
with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, sample))
