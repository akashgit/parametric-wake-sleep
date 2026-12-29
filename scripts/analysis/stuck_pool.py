"""Pool of Opus-stuck steps (pivot P0/P1). A step is Opus-stuck if Opus attempted it (RUN/opus_steps.jsonl: E6, E7 = src finish,
E8 = src beyond; 2 rounds with Lean feedback) and never proved it (non-INFRA records only).
For each stuck step: which arms' apprentices proved it (main step, or via a proved teach2 sub-ladder), and its ladder's status:
  left_union = main steps of the ladder proved by no arm and not by Opus;
  stuck ladder = every step in left_union is Opus-stuck (cracking them all gives a theorem beyond Opus's own ladder).
    python stuck_pool.py [RUN ...] [--upto R] [--out runs/bp/stuck_pool.jsonl]     (default: det1 det2 der1 con1)"""
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
runs = [a for a in sys.argv[1:] if not a.startswith("--") and not a.isdigit() and not a.endswith(".jsonl")] or ["det1", "det2", "der1", "con1"]
UPTO = B.arg("--upto", 99); OUT = B.arg("--out", os.path.join(B.ROOT, "runs/bp/stuck_pool.jsonl"))
T.ARM_CYCLES.update({"app": lambda c: c <= UPTO, "frozen": lambda c: c == 0 or 100 < c <= 100 + UPTO,
                     "retr": lambda c: c == 0 or 200 < c <= 200 + UPTO or 250 < c <= 250 + UPTO})
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
recs, summ = [], []
for run in runs:
    rd = os.path.join(B.ROOT, "runs/bp", run)
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    O = {}
    for x in jl(f"{rd}/opus_steps.jsonl"):
        if str(x.get("why", "")).startswith("INFRA"): continue
        o = O.setdefault((x["key"], x["step"]), dict(ok=False, srcs=set(), n=0)); o["ok"] |= bool(x["ok"]); o["srcs"].add(x.get("src", "E6")); o["n"] += 1
    P = {a: T.solved_steps(rd, arm=a) for a in ("app", "frozen", "retr")}
    def proved_by(k, nm):
        out = []
        for a, Pa in P.items():
            if nm in Pa.get(k, {}): out.append(a); continue
            s2 = T2.get((k, nm)); sp = Pa.get(k + "##" + nm, {})
            if s2 and all(x in sp for x, _ in s2["steps"]): out.append(a + "/sub")
        return out
    stuck = [(k, nm) for (k, nm), o in O.items() if not o["ok"] and k in L]
    n_lad = 0
    for k, nm in stuck:
        r = L[k]; names = [n for n, _ in r["steps"]]; i = names.index(nm)
        left = [n for n in names if not proved_by(k, n) and not O.get((k, n), {}).get("ok")]
        s2 = T2.get((k, nm))
        recs.append(dict(run=run, key=k, step=nm, idx=i, stmt=r["steps"][i][1], srcs=sorted(O[(k, nm)]["srcs"]), proved_by=proved_by(k, nm),
                         sub=[x for x, _ in s2["steps"]] if s2 else None, left_union=left,
                         stuck_ladder=bool(left) and all((k, n) in O and not O[(k, n)]["ok"] for n in left), nsteps=len(names)))
    R = [x for x in recs if x["run"] == run]
    lads = {x["key"] for x in R if x["stuck_ladder"]}
    summ.append((run, len(O), len(R), sum(bool(x["proved_by"]) for x in R), len(lads), sum(len(set(x["left_union"])) == 1 for x in R if x["stuck_ladder"])))
with open(OUT + ".new", "w") as f:
    for x in recs: f.write(json.dumps(x) + "\n")
os.replace(OUT + ".new", OUT)
print("| run | Opus-attempted steps | Opus-stuck | proved by some arm | stuck ladders | stuck steps that are the only one left |")
print("|---|---|---|---|---|---|")
for s in summ: print("| " + " | ".join(map(str, s)) + " |")
tot = [sum(s[i] for s in summ) for i in range(1, 6)]; print("| all | " + " | ".join(map(str, tot)) + " |")
print("stuck steps by source:", {k: sum(1 for x in recs if k in x["srcs"]) for k in ("E6", "finish", "beyond")},
      "| with a teach2 sub-ladder:", sum(1 for x in recs if x["sub"]), "| ->", OUT)
