"""Transfer test for the teacher-apprentice experiment: does practice on ladder steps (files 15-28) make the apprentice
better at WHOLE theorems of files it never practiced on (files 1-14)? Same prompt and n as det1's frozen arm.

    python bptransfer.py RUN ARM@PORT [--n 8] [--par 16] [--files 14]
state: runs/bp/RUN/transfer_ARM.jsonl ; compare with frozen.jsonl (det1, n = 8) on the same theorems
"""
import concurrent.futures as cf, json, os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpwake as B

rd = os.path.join(B.ROOT, "runs/bp", sys.argv[1]); arm = sys.argv[2]
if "@" in arm: a, port = arm.split("@"); B.ARMS[a] = dict(url=f"http://localhost:{port}/v1", model=a); arm = a
tasks = json.load(open(f"{rd}/tasks.json")); order = [f for f in B.region_files("New/Determinant") if any(t["file"] == f for t in tasks)]
files = set(order[:B.arg("--files", 14)]); key = lambda t: t["file"] + "::" + t["name"]
fr = {json.loads(l)["key"]: json.loads(l) for l in open(f"{rd}/frozen.jsonl")}
out = f"{rd}/transfer_{arm}.jsonl"; done = {r["key"] for r in map(json.loads, open(out)) if not r.get("infra")} if os.path.exists(out) else set()   # infra failures are retried
todo = [t for t in tasks if t["file"] in files and key(t) in fr and key(t) not in done]
print(f"{len(todo)} theorems of the first {len(files)} files", flush=True); lock = threading.Lock()

def one(t):
    prefix, lib = B.context(t, tasks, order)
    r = B.prover_task(arm, t, prefix, lib, B.arg("--n", 8)); r.pop("prompt", None)
    rec = dict(key=key(t), ok=r["ok"], npass=r["npass"], frozen_ok=bool(fr[key(t)].get("ok")), infra=r["infra"])
    with lock:
        with open(out, "a") as f: f.write(json.dumps(rec) + "\n")

with cf.ThreadPoolExecutor(B.arg("--par", 16)) as ex: list(ex.map(one, todo))
R = list({r["key"]: r for r in map(json.loads, open(out))}.values())    # last record per theorem (retries)
a = sum(r["ok"] for r in R); b = sum(r["frozen_ok"] for r in R)
print(f"{arm}: {a}/{len(R)} vs frozen (det1) {b}/{len(R)}; {arm}-only {sum(r['ok'] and not r['frozen_ok'] for r in R)}, frozen-only {sum(r['frozen_ok'] and not r['ok'] for r in R)}")
