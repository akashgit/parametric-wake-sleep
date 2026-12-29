"""P1(d) per-problem practice (test-time training), data side. For every file holding Opus-stuck steps (runs/bp/stuck_pool.jsonl):
  local set = every verified apprentice proof (all arms, all cycles; steps.jsonl + P1 runs given by --p1 TAGS) of a LOCAL item:
              a main ladder step or a teach2 sub-step of any ladder whose theorem is in that file;
  never included: a proof of a stuck step of the pool, or any proof whose text contains a stuck step's statement (the bug-17 leak).
Outputs, under runs/bp/ttt/NAME/:
  data/FILEID.jsonl   {prompt, response} training pairs (the stored practice prompt -> ```lean4 stmt := proof```), per file
  icl.jsonl           {key, step, examples}: the K local proofs most similar (BM25 on statements) to each stuck step, for the
                      in-context control (stuck_practice.py --icl)
  files.json          FILEID -> {run, file, stuck: [[key, step]...], n_train, n_items}
    python ttt_data.py NAME [--p1 TAG,TAG] [--k 4]"""
import collections, hashlib, json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
NAME = sys.argv[1]; K = B.arg("--k", 4); OUT = os.path.join(B.ROOT, "runs/bp/ttt", NAME); os.makedirs(f"{OUT}/data", exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
norm = lambda s: re.sub(r"\s+", " ", s.split(":=")[0]).strip()
body = lambda s: re.sub(r"^.*?\b(lemma|theorem)\s+\S+\s*", "", norm(s))         # statement without its name (a twin lemma elsewhere)
fid = lambda run, f: run + "_" + hashlib.md5(f.encode()).hexdigest()[:8]
pool = jl(os.path.join(B.ROOT, "runs/bp/stuck_pool.jsonl"))
stuck = {(x["key"], x["step"]) for x in pool}; stuck_stmts = {norm(x["stmt"]) for x in pool}; stuck_bodies = {body(x["stmt"]) for x in pool}
byfile = collections.defaultdict(list)
for x in pool: byfile[fid(x["run"], x["key"].split("::")[0])].append(x)
sys.path.insert(0, "/tmp/pc/idx"); from common import SparseBM25
files, icl = {}, []
for run in sorted({x["run"] for x in pool}):
    rd = os.path.join(B.ROOT, "runs/bp", run); fs = {x["key"].split("::")[0] for x in pool if x["run"] == run}
    pairs, seen = collections.defaultdict(list), set()
    def add(f, key, step, prompt, stmt, proof):
        if (key.split("##")[0], step) in stuck or not proof or not prompt: return
        resp = f"```lean4\n{stmt} :={proof.rstrip()}\n```"
        if body(stmt) in stuck_bodies or any(s in re.sub(r"\s+", " ", resp) for s in stuck_stmts if s): return       # leak guard
        if (key, step, proof.strip()) in seen: return
        seen.add((key, step, proof.strip())); pairs[f].append(dict(prompt=prompt, response=resp, key=key, step=step, stmt=stmt))
    for r in jl(f"{rd}/steps.jsonl"):
        f = r["key"].split("##")[0].split("::")[0]
        if r["ok"] and f in fs:
            for p in r.get("proofs") or [r["proof"]]: add(f, r["key"], r["step"], r.get("prompt"), r["stmt"], p)
    for f in fs:
        i = fid(run, f); D = pairs[f]
        with open(f"{OUT}/data/{i}.jsonl", "w") as fh:
            for d in D: fh.write(json.dumps(dict(prompt=d["prompt"], response=d["response"])) + "\n")
        files[i] = dict(run=run, file=f, stuck=[[x["key"], x["step"]] for x in byfile[i]], n_train=len(D), n_items=len({(d["key"], d["step"]) for d in D}))
        if D:
            ex = [d["response"] for d in D]; bm = SparseBM25([d["stmt"] for d in D])
            import numpy as np
            for x in byfile[i]:
                top = [ex[j] for j in np.argsort(-bm.scores(x["stmt"]), kind="stable")[:K]]
                icl.append(dict(key=x["key"], step=x["step"], examples=top))
with open(f"{OUT}/icl.jsonl", "w") as fh:
    for x in icl: fh.write(json.dumps(x) + "\n")
json.dump(files, open(f"{OUT}/files.json", "w"), indent=1)
n = [v["n_train"] for v in files.values()]
print(f"{NAME}: {len(files)} files, training pairs per file min {min(n)} median {sorted(n)[len(n) // 2]} max {max(n)} total {sum(n)}; "
      f"ICL entries {len(icl)} -> {OUT}")
