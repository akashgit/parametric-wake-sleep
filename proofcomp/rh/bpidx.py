"""Opus A/B on its own failures: does a trained lemma index (weights) give Opus the lemmas it was missing?

For each Opus failure in the test files that the fill pass already retried (its `opus3` call = control: same prompt
with BM25-retrieved statements from earlier region files, plus Opus's saved attempts), Opus gets one more call whose
retrieved-statements block comes from another retriever (same number of statements, same history):
  --ranked runs/X/ranked_goals.json   (index top names per task key; names already in the file prefix are skipped)
  --bm25wide                          (BM25 over the same candidate pool as the index: the whole importable library)
  --union PATH                        (BM25 interleaved with the index ranking at PATH; same k)

    python bpidx.py RUN ARM --ranked PATH | --bm25wide  [--k 12] [--par 16]
state: runs/bp/RUN/idx_ARM.jsonl
"""
import concurrent.futures as cf, json, os, re, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpwake as B
S = B.S
IDX = "/tmp/pc/idx2"


def main():
    run, arm = sys.argv[1], sys.argv[2]; rd = os.path.join(B.ROOT, "runs/bp", run); k = B.arg("--k", 12)
    tasks = json.load(open(f"{rd}/tasks.json")); order = [f for f in B.region_files("New/Determinant") if any(t["file"] == f for t in tasks)]
    I = json.load(open(f"{IDX}/index.json")); G = {json.loads(l)["key"]: json.loads(l) for l in open(f"{IDX}/rank_goals.jsonl")}
    holes = {json.loads(l)["key"]: json.loads(l)["hole"] for l in open(f"{IDX}/hole_goals.jsonl")} if "--hole" in sys.argv else {}
    if "--ranked" in sys.argv: ranked = json.load(open(B.arg("--ranked", "")))
    else:
        sys.path.insert(0, "/tmp/pc/idx"); from common import SparseBM25
        import numpy as np
        names = list(I); pos = {n: i for i, n in enumerate(names)}; bm = SparseBM25([I[n]["stmt"] for n in names]); ranked = {}
        HG = {json.loads(l)["key"]: json.loads(l)["stmt"] for l in open(f"{IDX}/hole_goals.jsonl")} if holes else {}
        for key, g in G.items():
            s = bm.scores(HG.get(key, g["stmt"])); U = [u for u in g["usable"] if u != g["name"]]; ii = np.array([pos[u] for u in U])
            ranked[key] = [U[j] for j in np.argsort(-s[ii], kind="stable")[:30]]
    if "--union" in sys.argv:   # interleave the BM25 ranking with an index ranking: same k, about half from each
        R2 = json.load(open(B.arg("--union", "")))
        ranked = {kk: list(dict.fromkeys(x for pr in zip(v, R2.get(kk, v)) for x in pr)) for kk, v in ranked.items()}
    fill ={json.loads(l)["key"]: json.loads(l) for l in open(f"{rd}/fill.jsonl")}
    op = {json.loads(l)["key"]: json.loads(l) for l in open(f"{rd}/opus.jsonl")}
    out = f"{rd}/idx_{arm}.jsonl"; done = {json.loads(l)["key"] for l in open(out)} if os.path.exists(out) else set()
    key = lambda t: t["file"] + "::" + t["name"]
    fresh = "--fresh" in sys.argv     # every task of the test files, round 1 from scratch (no history); compare with opus.jsonl round-1 results
    if fresh: todo = [t for t in tasks if key(t) in ranked and key(t) not in done]
    else: todo = [t for t in tasks if key(t) in fill and "exc" not in fill[key(t)] and key(t) in ranked and key(t) not in done and (not holes or key(t) in holes)]
    print(f"{len(todo)} failures (with a fill-pass control) to retry with {arm}", flush=True)
    lock = threading.Lock()

    def one(t):
        prefix, _ = B.context(t, tasks, order)
        top = [n for n in ranked[key(t)] if I[n]["file"] != t["file"]][:k]
        lib = ("/-- Statements from other files of this development that may help (available by name):\n" + "\n\n".join(I[n]["stmt"] for n in top) + "\n-/\n\n") if top else ""
        att = [] if fresh else (op[key(t)].get("att") or [])
        code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
        prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
        hist = "".join(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(a['proof'] or '').rstrip()}\n```\nLean reported:\n{a['err']}\nFix it." for a in att)
        if holes:      # --hole: show the attempt with the stuck step as `sorry`, the stuck goal, and the lemmas retrieved for THAT goal
            sk = re.sub(r"set_option pp\.coercions false in set_option pp\.fieldNotation false in extract_goal using bphole_\d+|extract_goal using bphole_\d+", "-- (stuck here)", fill[key(t)].get("sketch_proof", ""))
            if sk: hist += f"\n\nYour latest attempt, cut where Lean failed (the rest is `sorry`):\n```lean4\n{t['stmt']} :={sk.rstrip()}\n```"
            hist += ("\n\nAt that point the remaining goal is (printed as a standalone statement):\n```lean4\n" + holes[key(t)] + "\n```\n"
                     "These existing results of the development were retrieved for that goal and may close it or the step before it:\n```lean4\n" + "\n\n".join(I[n]["stmt"] for n in top) + "\n```")
        try:
            o = B.opus(prompt + hist); p = B.extract(o, t["name"]); ok, err = B.check(t, prefix, [p])[0]
        except Exception as e: ok, err, p = False, f"EXC {e}", None
        r0 = op.get(key(t), {})
        rec = dict(key=key(t), file=t["file"], name=t["name"], ok=ok, why=err[:300], top=top, opus3_ok=fill.get(key(t), {}).get("opus3_ok"),
                   orig_r1_ok=bool(r0.get("ok") and r0.get("rounds") == 1), orig_ok=bool(r0.get("ok")))
        if ok: rec["proof"] = p
        with lock:
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
            print(t["name"], arm, ok, "| opus3", rec["opus3_ok"], "| orig r1", rec["orig_r1_ok"], flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 16)) as ex: list(ex.map(one, todo))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
