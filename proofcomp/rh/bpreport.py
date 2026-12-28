"""Report for blueprint wake-sleep runs: per file, solved counts for Opus and every prover arm, and Opus+arm unions.
    python bpreport.py RUN [RUN2 ...]     (Opus results are read from the first run)"""
import json, os, sys, collections
runs = sys.argv[1:]; base = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/")
T = json.load(open(f"{base}{runs[0]}/tasks.json")); files = list(dict.fromkeys(t["file"] for t in T))
load = lambda p: {json.loads(l)["key"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
R = {"opus": load(f"{base}{runs[0]}/opus.jsonl")}
for r in runs:
    for a in ("frozen", "sleep", "study", "studysleep"):
        d = load(f"{base}{r}/{a}.jsonl")
        if d: R[a] = d
arms = [a for a in R if a != "opus"]
sl = []
for r in runs:
    for fn in os.listdir(f"{base}{r}"):
        if fn.startswith("sleeps"): sl += [json.loads(l) for l in open(f"{base}{r}/{fn}")]
key = lambda t: f"{t['file']}::{t['name']}"
ok = lambda a, k: R[a].get(k, {}).get("ok", False)
print(f"{'#':>3} {'file':34} {'n':>3} {'opus':>4} " + " ".join(f"{a[:6]:>6}" for a in arms) + "  | Opus+arm: " + " ".join(f"{a[:6]:>6}" for a in arms))
cum = collections.Counter(); nf = 0; nfull = 0; nthm = 0
for i, f in enumerate(files):
    ks = [key(t) for t in T if t["file"] == f]
    have = [a for a in arms if all(k in R[a] for k in ks)]
    if not have: break
    nf += 1; c = {"n": len(ks), "opus": sum(ok("opus", k) for k in ks)}
    for a in arms:
        c[a] = sum(ok(a, k) for k in ks) if a in have else None
        c["U" + a] = sum(ok(a, k) or ok("opus", k) for k in ks) if a in have else None
    if len(have) == len(arms):      # TOTAL counts only files every arm has finished
        for x, v in c.items(): cum[x] += v
        for a in arms: cum["only" + a] += sum(ok(a, k) and not ok("opus", k) for k in ks)
        nfull += 1; nthm += len(ks)
    fmt = lambda v: f"{v:>6}" if v is not None else f"{'-':>6}"
    print(f"{i+1:>3} {f.replace('New/Determinant/', '')[:34]:34} {c['n']:>3} {c['opus']:>4} " + " ".join(fmt(c[a]) for a in arms) + "  |           " + " ".join(fmt(c['U' + a]) for a in arms))
n = nthm
if n:
    print(f"    TOTAL over the {nfull} files all arms finished, {n} theorems: opus {cum['opus']/n:.1%} | " + " ".join(f"{a} {cum[a]/n:.1%}" for a in arms) + " | opus+: " + " ".join(f"{a} {cum['U'+a]/n:.1%}" for a in arms))
    print("    solved by the arm but not by Opus: " + " ".join(f"{a} {cum['only'+a]}" for a in arms))
print(f"opus done {len(R['opus'])}/{len(T)} ok {sum(r['ok'] for r in R['opus'].values())}; sleeps: " + ", ".join(f"{s.get('arm','sleep')}#{s['k']} after file {s['after_file']} ({s['n']} proofs, {s['secs']}s)" for s in sl))
