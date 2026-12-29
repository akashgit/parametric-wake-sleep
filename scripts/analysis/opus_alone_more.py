"""Equal-budget control (E2): can Opus ALONE prove the targets with more Opus calls? For a fixed random sample of targets (Opus failed
its 2 baseline rounds) plus every target that some arm of the system proved (system*.jsonl), Opus gets 2 MORE rounds with Lean
feedback: the baseline's own prompt and checker (bpwake.opus_task; region context + retrieved statements). So Opus alone spends 4
calls per theorem, against the system's 2 baseline + ladder (+ re-plans).
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 python opus_alone_more.py RUN [--sample 40] [--seed 0] [--par 8]   -> RUN/opus_more.jsonl (resumable)"""
import concurrent.futures as cf, json, os, random, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
run = sys.argv[1]; rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
os.environ.setdefault("OPUS_TAG", f"{run}_opus_more")
sample = random.Random(B.arg("--seed", 0)).sample(sorted(targets, key=key), min(B.arg("--sample", 40), len(targets)))
solved = set()
for f in ("system.jsonl", "system_frozen.jsonl", "system_retr.jsonl"):
    if os.path.exists(f"{rd}/{f}"): solved |= {r["key"] for r in map(json.loads, open(f"{rd}/{f}")) if r["ok"]}
out = f"{rd}/opus_more.jsonl"
done = {r["key"] for r in map(json.loads, open(out)) if not r.get("why", "").startswith(("INFRA", "EXC"))} if os.path.exists(out) else set()
sk = {key(t) for t in sample}
todo = [t for t in targets if (key(t) in sk or key(t) in solved) and key(t) not in done]
print(f"{run}: sample {len(sample)}, system-solved {len(solved)}, to run {len(todo)}", flush=True); lock = threading.Lock()


def one(t):
    try:
        prefix, lib = B.context(t, tasks, order); r = B.opus_task(t, prefix, lib, 2); r.pop("att", None)
    except Exception as e: r = dict(ok=False, why=f"EXC {type(e).__name__}: {e}"[:300], rounds=0)
    rec = dict(key=key(t), name=t["name"], in_sample=key(t) in sk, system_solved=key(t) in solved, **r)
    with lock:
        with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
        print(t["name"], "OPUS SOLVED" if rec["ok"] else "failed", rec.get("rounds"), rec.get("why", "")[:80], flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, todo))
print("DONE", flush=True)
