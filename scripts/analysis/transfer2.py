"""E4, transfer beyond the plans: does practice on Opus's ladder steps make the helper better at proving WHOLE theorems directly
(no ladder, no Opus) in files that no problem set used and the helper never trained on? Held-out pool: Derivatives files after
der1's first 10 and Congruences files after con1's first 15; a fixed random sample of --k per region. Each arm gets the same prompt
(bpwake.prover_task: region context, n samples) and the fixed checker; proofs are stored (for audits).
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 python transfer2.py NAME@PORT [--n 8] [--k 150] [--par 12]   -> runs/bp/transfer2/NAME.jsonl
    retrieval control ("text instead of weights"): --retrieve 4 --retrieve-data runs/bp/clean/data_R.jsonl --tag OUTNAME
      (the base prover with the 4 most similar verified proofs of the helper's training data in the prompt, as in practice)
    python transfer2.py --compare A B                                                                 (paired sign test)"""
import concurrent.futures as cf, json, math, os, random, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
OUT = os.path.join(B.ROOT, "runs/bp/transfer2"); os.makedirs(OUT, exist_ok=True)
if sys.argv[1] == "--compare":
    L = lambda a: {r["key"]: r for r in map(json.loads, open(f"{OUT}/{a}.jsonl")) if not r.get("infra")}
    A, Bn = L(sys.argv[2]), L(sys.argv[3]); com = sorted(set(A) & set(Bn))
    w = sum(A[k]["ok"] and not Bn[k]["ok"] for k in com); l = sum(Bn[k]["ok"] and not A[k]["ok"] for k in com)
    n = w + l; p = min(1, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1
    for reg in ("Derivatives", "Congruences", ""):
        c = [k for k in com if reg in k]
        print(f"{reg or 'all'}: {len(c)} theorems; {sys.argv[2]} {sum(A[k]['ok'] for k in c)} vs {sys.argv[3]} {sum(Bn[k]['ok'] for k in c)}")
    print(f"only-{sys.argv[2]} {w}, only-{sys.argv[3]} {l}, sign p = {p:.4f}"); sys.exit(0)
arm = sys.argv[1]; a, port = arm.split("@"); B.ARMS[a] = dict(url=f"http://localhost:{port}/v1", model=a)
pool = []
for run, reg in (("der1", "New/Derivatives"), ("con1", "New/Congruences")):
    rd = os.path.join(B.ROOT, "runs/bp", run); tasks = json.load(open(f"{rd}/tasks.json")); M = json.load(open(f"{rd}/meta.json"))
    order = [f for f in B.region_files(reg) if any(t["file"] == f for t in tasks)]; held = set(order[M["files"][1]:])
    cand = sorted((t for t in tasks if t["file"] in held), key=lambda t: t["file"] + "::" + t["name"])
    pool += [(t, tasks, order) for t in random.Random(0).sample(cand, min(B.arg("--k", 150), len(cand)))]
key = lambda t: t["file"] + "::" + t["name"]; out = f"{OUT}/{B.arg('--tag', a)}.jsonl"
K = B.arg("--retrieve", 0)
if K:      # same retrieval as bpteach.practice --retrieve: BM25 on statements over the helper's training data
    sys.path.insert(0, "/tmp/pc/idx"); from common import SparseBM25; import numpy as np
    EX = [json.loads(l)["response"] for l in open(B.arg("--retrieve-data", ""))]; BM = SparseBM25([e.split(":=")[0] for e in EX])
    _orig_prover = B.prover
    def _prover(arm_, prompt, n):
        top = [EX[j] for j in np.argsort(-BM.scores(_cur.stmt), kind="stable")[:K]]
        return _orig_prover(arm_, "Verified proofs of similar statements from this development (for reference):\n\n" + "\n\n".join(top) + "\n\n" + prompt, n)
    B.prover = _prover
_cur = threading.local()
done = {r["key"] for r in map(json.loads, open(out)) if not r.get("infra")} if os.path.exists(out) else set()
todo = [x for x in pool if key(x[0]) not in done]; lock = threading.Lock(); dead = dict(run=0)
import urllib.request
try: assert any(m["id"] == a for m in json.load(urllib.request.urlopen(f"http://localhost:{port}/v1/models", timeout=15))["data"])
except Exception: sys.exit(f"ABORT: {a} is not served on :{port}")
print(f"{a}: {len(pool)} held-out theorems, {len(todo)} to try", flush=True)


def one(x):
    t, tasks, order = x
    try:
        _cur.stmt = t["stmt"]; prefix, lib = B.context(t, tasks, order); r = B.prover_task(a, t, prefix, lib, B.arg("--n", 8)); r.pop("prompt", None)
    except Exception as e: r = dict(ok=False, proof=None, npass=0, infra=True, why=f"EXC {e}"[:200])
    with lock:
        dead["run"] = dead["run"] + 1 if r.get("why") == "banned/none" else 0      # every sample empty / no code block: a dead server?
        if dead["run"] >= 24: print("ABORT: 24 theorems in a row without a single proof candidate", flush=True); os._exit(3)
        with open(out, "a") as f: f.write(json.dumps(dict(key=key(t), **r)) + "\n")
        print(t["name"], "OK" if r["ok"] else "-", flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex: list(ex.map(one, todo))
print("DONE", flush=True)
