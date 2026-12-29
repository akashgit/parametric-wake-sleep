"""Headline table of the clean replication (docs/self_extension/STATE.md §0).      python headline.py [RUN ...]  (default det1 det2 der1 con1)
Per set: Opus-failed targets, valid ladders, sub-ladders; whole theorems proved per arm after each round (system*.jsonl `round`);
trained vs frozen and trained vs retrieval (only-A / only-B, two-sided sign test); steps solved per arm (main + sub-ladder steps,
cumulative over the arm's own cycles); Opus $ (ledger tags RUN_*) and $ per whole theorem of the trained arm."""
import collections, json, math, os, sys
STRICT = "--strict" in sys.argv     # count only whole-theorem proofs that passed the strict audit (audit_system.jsonl)
BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp"); RUNS = [a for a in sys.argv[1:] if not a.startswith("--")] or ["det1", "det2", "der1", "con1"]
ARMS = {"app": ("trained", "system.jsonl", lambda c: c < 100), "frozen": ("frozen", "system_frozen.jsonl", lambda c: c == 0 or 100 <= c < 200),
        "retr": ("retrieval", "system_retr.jsonl", lambda c: c == 0 or 200 <= c < 300)}
def sign(x, y):
    n = x + y; k = min(x, y); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
def jl(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
led = collections.defaultdict(float)
for r in jl(os.path.expanduser("~/frontier-math/wake-sleep/runs/opus_ledger.jsonl")): led[r.get("tag", "").split("_")[0]] += r.get("cost", 0)
rows = []
for run in RUNS:
    rd = f"{BP}/{run}"; T = jl(f"{rd}/teach.jsonl"); T2 = jl(f"{rd}/teach2.jsonl"); St = jl(f"{rd}/steps.jsonl")
    lad = [r for r in T if r.get("ok")]; nsteps = sum(len(r["steps"]) for r in lad)
    W = {a: collections.defaultdict(set) for a in ARMS}
    AU = {(x["arm"], x["key"]): x["ok"] for x in jl(f"{rd}/audit_system.jsonl") if not x.get("infra")}
    for a, (_, f, _) in ARMS.items():
        for r in jl(f"{rd}/{f}"):
            if r["ok"] and "round" in r and (not STRICT or AU.get((a, r["key"]))): W[a][r["round"] % 50].add(r["key"])   # 25R (leak redo) = round R
    K = max([k for a in W for k in W[a]] + [0])
    cum = {a: [set().union(*[W[a][k] for k in range(j + 1)]) for j in range(K + 1)] for a in ARMS}
    solved = {a: {(r["key"], r["step"]) for r in St if r["ok"] and ARMS[a][2](r["cycle"])} for a in ARMS}
    main = {(r["key"], nm) for r in lad for nm, _ in r["steps"]}
    print(f"\n## {run}: {len(T)} targets (Opus failed 2 rounds), {len(lad)} valid ladders ({nsteps} steps), {sum(bool(x.get('ok')) for x in T2)} sub-ladders; Opus ${led.get(run, 0):.0f} in the ledger")
    print("| arm | " + " | ".join(f"round {j}" for j in range(K + 1)) + " | main steps solved |")
    print("|---|" + "---|" * (K + 2))
    for a, (nm, _, _) in ARMS.items():
        print(f"| {nm} | " + " | ".join(str(len(cum[a][j])) for j in range(K + 1)) + f" | {len(solved[a] & main)}/{len(main)} |")
    A, F, Rt = cum["app"][K], cum["frozen"][K], cum["retr"][K]
    print(f"- trained vs frozen (round {K}): only-trained {len(A - F)}, only-frozen {len(F - A)}, sign p = {sign(len(A - F), len(F - A)):.4f}")
    print(f"- trained vs retrieval: only-trained {len(A - Rt)}, only-retrieval {len(Rt - A)}, sign p = {sign(len(A - Rt), len(Rt - A)):.4f}")
    print(f"- steps: trained {len(solved['app'] & main)} vs frozen {len(solved['frozen'] & main)}; only-trained {len((solved['app'] - solved['frozen']) & main)}, only-frozen {len((solved['frozen'] - solved['app']) & main)}, sign p = {sign(len((solved['app'] - solved['frozen']) & main), len((solved['frozen'] - solved['app']) & main)):.4f}")
    if A: print(f"- Opus $ per whole theorem of the trained system: ${led.get(run, 0) / len(A):.2f} (ladders + re-plans{' + baseline' if run in ('der1', 'con1') else ''})")
    rows.append((run, len(T), len(lad), len(A), len(F), len(Rt), len(A - F), len(F - A), len(A - Rt), len(Rt - A), len(Rt - F), len(F - Rt)))
print(f"\n{'STRICT (audited) ' if STRICT else ''}whole theorems after the last round\n| set | targets | ladders | trained | frozen | retrieval |\n|---|---|---|---|---|---|")
for r in rows: print("| " + " | ".join(map(str, r[:6])) + " |")
tA, tF = sum(r[3] for r in rows), sum(r[4] for r in rows); print(f"| total | {sum(r[1] for r in rows)} | {sum(r[2] for r in rows)} | {tA} | {tF} | {sum(r[5] for r in rows)} |")
w = [sum(r[i] for r in rows) for i in range(6, 12)]
print(f"pooled: trained vs frozen only {w[0]}:{w[1]} p = {sign(w[0], w[1]):.4f}; trained vs retrieval only {w[2]}:{w[3]} p = {sign(w[2], w[3]):.4f}; retrieval vs frozen only {w[4]}:{w[5]} p = {sign(w[4], w[5]):.4f}")
