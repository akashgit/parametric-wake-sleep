"""P1 test-time scaling curves: expected number of Opus-stuck steps cracked with k fresh samples per step, per protocol, on the
steps every given protocol attempted. Unbiased pass@k per step (Chen et al. 2021) from the stored per-sample pass bits; for a
population of K members, k/K samples are drawn from each member (1 - prod_m C(n_m - c_m, k/K) / C(n_m, k/K)).
TAG+TAG2 pools two runs of the same protocol (e.g. retry128+retry128b = 256 samples per step).
    python p1_curves.py TAG [TAG ...] [--ks 8,16,32,64,128] [--json OUT] [--new-only]
--new-only: only stuck steps never proved by any apprentice arm before P1 (rules out memorised training proofs)."""
import json, math, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/scripts/analysis"))
P1 = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/p1")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
ks = [int(k) for k in (sys.argv[sys.argv.index("--ks") + 1] if "--ks" in sys.argv else "1,2,4,8,16,32,64,128").split(",")]
args = [a for a in args if a != (sys.argv[sys.argv.index("--ks") + 1] if "--ks" in sys.argv else None)]
if "--json" in sys.argv: args = [a for a in args if a != sys.argv[sys.argv.index("--json") + 1]]


def load(tag):
    """step -> {member: (n, c)} pooled over the '+'-joined runs; also whether any confirmed proof exists."""
    out = {}
    for t in tag.split("+"):
        seen = set()
        for l in open(f"{P1}/{t}.jsonl"):
            x = json.loads(l); s = (x["key"], x["step"])
            if x.get("infra") or s in seen: continue
            seen.add(s); d = out.setdefault(s, dict(m={}, ok=False)); d["ok"] |= x["ok"]
            for m, b in zip(x["models"], x["bits"]):
                n, c = d["m"].get(m, (0, 0)); d["m"][m] = (n + 1, c + (b == "1"))
    return out


def passk(m, k):
    K = len(m); per = k // K
    if per < 1: return None
    q = 1.0
    for n, c in m.values():
        if per > n: return None
        q *= math.comb(n - c, per) / math.comb(n, per)
    return 1 - q


R = {t: load(t) for t in args}
common = set.intersection(*(set(r) for r in R.values()))
if "--new-only" in sys.argv:     # only stuck steps no apprentice arm ever proved in rounds 0-3 (their proofs cannot be in any training set)
    pool = {(x["key"], x["step"]): x for x in map(json.loads, open(os.path.join(os.path.dirname(P1), "stuck_pool.jsonl")))}
    common = {s for s in common if s in pool and not pool[s]["proved_by"]}
print(f"{len(common)} steps attempted by all of: {', '.join(args)}")
print("| protocol | " + " | ".join(f"k={k}" for k in ks) + " | cracked (confirmed) |")
print("|---|" + "---|" * (len(ks) + 1))
res = {}
for t in args:
    row = []
    for k in ks:
        v = [passk(R[t][s]["m"], k) for s in common]
        row.append(None if any(x is None for x in v) else sum(v))
    res[t] = dict(ks=ks, expected=row, cracked=sum(R[t][s]["ok"] for s in common), n_steps=len(common))
    print(f"| {t} | " + " | ".join("—" if x is None else f"{x:.1f}" for x in row) + f" | {res[t]['cracked']} |")
if "--json" in sys.argv: json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
