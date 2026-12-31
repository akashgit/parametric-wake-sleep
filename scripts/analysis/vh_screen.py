"""PREREG_R38.md M2 (31 Dec 2026): screen for a larger VERY-HARD set, selected on Opus-alone outcomes only.
Candidates:
  E2rest: the theorems of Opus's random sample (E2: 40 per set, all failed attempts 1-2) that also failed attempts 3-4 and were NOT
          among v2's 48 (94 theorems).
  E8det1: the det1 theorems of E8 that survived 8 Opus attempts WITHOUT the library-wide lemma list (11), re-checked with it.
Each gets ONE fresh session of 4 attempts (the O procedure: Lean feedback, high effort, BOTH lemma lists = attempts 5-8).
Very hard = fails all 4. Output runs/bp/vh/screen.jsonl (one record per theorem, resumable).
Usage: OPUS_TAG=vh_screen python3 scripts/analysis/vh_screen.py [--par 12] [--dry]"""
import concurrent.futures as cf, json, os, sys, threading
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
OUT = os.path.join(B.ROOT, "runs/bp/vh"); os.makedirs(OUT, exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
lock = threading.Lock(); RUNS = {}
def tot(u): return u["ctx"] + u["out"]


def run_data(run):
    with lock:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd)
            RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks})
        return RUNS[run]


def candidates():
    k48 = {x["key"] for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/targets.json")))}
    C = []
    for r in ("det1", "det2", "der1", "con1"):
        for d in jl(os.path.join(B.ROOT, f"runs/bp/{r}/opus_more.jsonl")):
            if d.get("in_sample") and not d.get("ok") and d["key"] not in k48: C.append(dict(group="E2rest", run=r, key=d["key"], name=d["name"]))
    for d in jl(os.path.join(B.ROOT, "runs/bp/det1/beyond_opus.jsonl")):
        if d.get("more_ok") is False: C.append(dict(group="E8det1", run="det1", key=d["key"], name=d["name"]))
    seen, U = set(), []
    for c in C:
        if c["key"] not in seen: seen.add(c["key"]); U.append(c)
    return U


def one(c):
    Dd = run_data(c["run"]); t = Dd["TK"][c["key"]]; prefix, lib = B.context(t, Dd["tasks"], Dd["order"])
    lib = T.libtext(Dd["I"], Dd["fb"][c["key"]]["top"]) + "\n" + lib
    B._ouse.all = []; m = B.opus_task(t, prefix, lib, 4); allu = list(B._ouse.all)
    rec = dict(c, ok=bool(m.get("ok")), rounds=m.get("rounds"), proof=m.get("proof"), why=str(m.get("why", ""))[:400],
               infra=str(m.get("why", "")).startswith("INFRA"), use=allu, tot=sum(tot(u) for u in allu),
               out=sum(u["out"] for u in allu), usd=round(sum(u["cost"] for u in allu), 3))
    with lock, open(f"{OUT}/screen.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    print("SCREEN", c["group"], c["run"], c["name"][:45], "ok" if rec["ok"] else ("INFRA" if rec["infra"] else "fail"), rec["rounds"], f"${rec['usd']}", flush=True)


if __name__ == "__main__":
    C = candidates(); done = {y["key"] for y in jl(f"{OUT}/screen.jsonl") if not y.get("infra")}
    print(f"candidates {len(C)} (E2rest {sum(c['group']=='E2rest' for c in C)}, E8det1 {sum(c['group']=='E8det1' for c in C)}); done {len(done & {c['key'] for c in C})}", flush=True)
    if "--dry" in sys.argv: sys.exit()
    todo = [c for c in C if c["key"] not in done]
    with cf.ThreadPoolExecutor(B.arg("--par", 12)) as ex: list(ex.map(one, todo))
    print("=== DONE", flush=True)
