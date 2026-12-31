"""Track A report: screening denominators and per-candidate numbers from runs/bp/hunt/A/*.jsonl.
    python3 scripts/analysis/hunt_A_report.py   (prints markdown tables)"""
import collections, json, os
A = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
C = {c["id"]: c for c in jl(f"{A}/cands.jsonl")}
def scr(tag):
    d = {}
    for y in jl(f"{A}/screen_{tag}.jsonl"):
        if not y.get("infra"): d[y["id"]] = y
    return d
def ops(stage):
    d = {}
    for y in jl(f"{A}/opus_{stage}.jsonl"):
        if not y.get("infra"): d[y["id"]] = y
    return d
excl = json.load(open(f"{A}/excluded_known_opus.json")) if os.path.exists(f"{A}/excluded_known_opus.json") else []
b, br, t3r, t3s, bs = scr("base256"), scr("base256r"), scr("tr3r"), scr("tr3s"), scr("base256s")
t3n, bn = scr("tr3n"), scr("base256n")
o8, o8r, o8s, o8n = ops("opus8"), ops("opus8r"), ops("opus8s"), ops("opus8n")
surv = lambda y: y["npass"] == 0 and y["n_checked"] == y["n_unique"] and y["n"] >= 256

def grp(i): return C[i]["src"] if C[i]["src"] != "clean" else "clean"
print("## Stage 1 pool (prover-proved items): untrained screen -> Opus 8 attempts\n")
print("| source | pool | excluded (Opus already proved it, same context) | untrained screened | untrained 0/256 | Opus 8 screened | Opus proved | Opus failed 8 |\n|---|---|---|---|---|---|---|---|")
for src, pool in (("clean", 186), ("v23", 207)):
    ids = [i for i in b if grp(i) == src]; s = [i for i in ids if surv(b[i])]; o = [i for i in s if i in o8]
    ex = sum(1 for e in excl if (e[0].split("|")[0] == "v23") == (src == "v23"))
    print(f"| {src} | {pool} | {ex} | {len(ids)} | {len(s)} | {len(o)} | {sum(o8[i]['ok'] for i in o)} | {sum(not o8[i]['ok'] for i in o)} |")
print("\n## Widening 1: retrieval-only steps (plain prompt): untrained -> trained bpc3 -> Opus\n")
s = [i for i in br if surv(br[i])]; tt = [i for i in s if i in t3r]; tp = [i for i in tt if t3r[i]["npass"] > 0]; o = [i for i in tp if i in o8r]
print(f"pool 69; untrained screened {len(br)}; 0/256 {len(s)}; trained screened {len(tt)}; trained proves {len(tp)}; Opus screened {len(o)}; Opus proved {sum(o8r[i]['ok'] for i in o)}; Opus failed 8 {sum(not o8r[i]['ok'] for i in o)}")
print("\n## Widening 2: Opus-stuck (A2) never-proved steps: trained bpc3 -> untrained -> Opus\n")
t3s2 = scr("tr3s2"); tp1 = [i for i in t3s if t3s[i]["npass"] > 0]; tp2 = [i for i in t3s2 if t3s2[i]["npass"] > 0]
print(f"first pass bpc3 64 fresh (4 items 256): {len(t3s)} screened, {len(tp1)} proved; second pass +128 fresh on the 0/64 items (tr3s2): {len(t3s2)} screened, {len(tp2)} proved")
tp = tp1 + tp2; u = [i for i in tp if i in bs]; us = [i for i in u if surv(bs[i])]; o = [i for i in us if i in o8s]
print(f"pool 225; trained screened {len(t3s)}; trained proves {len(tp)}; untrained screened {len(u)}; untrained 0/256 {len(us)}; Opus screened {len(o)}; Opus proved {sum(o8s[i]['ok'] for i in o)}; Opus failed 8 {sum(not o8s[i]['ok'] for i in o)}")
print("\n## Widening 3: never-proved, never-Opus steps: trained bpc3 (64 fresh; the first 25 items 128) -> untrained 256 -> Opus 8\n")
tp = [i for i in t3n if t3n[i]["npass"] > 0]; u = [i for i in tp if i in bn]; us = [i for i in u if surv(bn[i])]; o = [i for i in us if i in o8n]
print(f"pool 1446; trained screened {len(t3n)} (n=64: {sum(1 for y in t3n.values() if y['n'] == 64)}, n=128: {sum(1 for y in t3n.values() if y['n'] == 128)}); trained proves {len(tp)}; untrained screened {len(u)}; untrained 0/256 {len(us)}; Opus screened {len(o)}; Opus proved {sum(o8n[i]['ok'] for i in o)}; Opus failed 8 {sum(not o8n[i]['ok'] for i in o)}")
allo = list(o8.values()) + list(o8r.values()) + list(o8s.values()) + list(o8n.values())
print(f"\nOpus screen totals: {len(allo)} items, ${sum(y['cost'] for y in allo):.2f}, attempts {sum(y['rounds'] or 0 for y in allo)}, "
      f"context tokens {sum(y['ctx_tokens'] for y in allo):,}, output tokens {sum(y['out_tokens'] for y in allo):,}; "
      f"solved at attempt: {dict(sorted(collections.Counter(y['rounds'] for y in allo if y['ok']).items()))}")
fails = [y for y in allo if not y["ok"]]
if fails:
    print("\n## Items Opus failed 8 times\n")
    for y in fails: print("-", y["id"], f"${y['cost']:.2f}", y["ctx_tokens"], y["out_tokens"])
