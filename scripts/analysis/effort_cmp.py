import json, sys, collections
rd = "/Users/akasriva/frontier-math/wake-sleep/runs/bp/det1"; e = sys.argv[1]
P = [json.loads(l) for l in open(f"{rd}/teach_{e}.jsonl")]; keys = {r["key"] for r in P}
X = {r["key"]: r for r in map(json.loads, open(f"{rd}/teach.jsonl")) if r["key"] in keys}
def steps_ok(path, cyc=0):
    s = collections.defaultdict(set)
    for r in map(json.loads, open(path)):
        if r["ok"] and r["cycle"] == cyc: s[r["key"]].add(r["step"])
    return s
Sx, Se = steps_ok(f"{rd}/steps.jsonl"), steps_ok(f"{rd}/steps_{e}.jsonl")
led = [json.loads(l) for l in open("/Users/akasriva/frontier-math/wake-sleep/runs/opus_ledger.jsonl")]
ce = sum(r["cost"] for r in led if r["tag"] == f"pilot_{e}"); oe = [r["out"] for r in led if r["tag"] == f"pilot_{e}"]
for name, L, S_ in (("xhigh", X, Sx), (e, {r["key"]: r for r in P}, Se)):
    ok = [r for r in L.values() if r.get("ok")]; ns = sum(len(r["steps"]) for r in ok)
    pr = sum(len(S_[r["key"]] & {n for n, _ in r["steps"]}) for r in ok)
    full = sum({n for n, _ in r["steps"]} <= S_[r["key"]] for r in ok)
    print(f"{name:7s} valid {len(ok)}/{len(L)}  calls {sum(r['calls'] for r in L.values())}  steps {ns} ({ns/max(1,len(ok)):.1f}/ladder)  proved {pr} ({pr/max(1,ns):.0%})  fully proved ladders {full}")
print(f"{e}: ${ce:.2f} for {len(oe)} calls (${ce/max(1,len(oe)):.2f}/call, {sum(oe)/max(1,len(oe)):.0f} output tokens/call); xhigh history: ~$0.55/call, ~25k output tokens/call")
