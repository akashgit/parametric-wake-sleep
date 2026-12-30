"""Pooled paired analysis of the long-session test (session_pilot.py): retry vs offload arms.
    python scripts/analysis/session_analysis.py runs/bp/session runs/bp/session_long"""
import json, sys, math, collections
jl = lambda p: [json.loads(l) for l in open(p)]
def sign_p(b, c):          # two-sided exact sign test on discordant pairs
    n = b + c; k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
tot = collections.Counter(); thirds = collections.defaultdict(collections.Counter); post = collections.Counter()
for d in sys.argv[1:]:
    S = jl(f"{d}/steps.jsonl"); C = jl(f"{d}/calls.jsonl")
    for (run, fn) in sorted({(x["run"], x["file"]) for x in S}):
        by = {a: {x["step"]: x for x in S if (x["run"], x["file"], x["arm"]) == (run, fn, a)} for a in ("retry", "offload", "offload_proof", "side")}
        # compaction point in the retry arm: first call whose context is < half the previous one (same session)
        cr = [c for c in C if (c["run"], c["file"], c["arm"]) == (run, fn, "retry")]
        comp = next((cr[i]["step"] for i in range(1, len(cr)) if cr[i]["ctx"] < 0.5 * cr[i - 1]["ctx"] and cr[i]["sid"] == cr[i - 1]["sid"] and cr[i - 1]["ctx"] > 150000), None)
        ci = by["retry"][comp]["i"] if comp else 10**9
        n = max(x["i"] for x in by["retry"].values()) + 1
        for oa in ("offload", "offload_proof", "side"):
            com = [k for k in by["retry"] if k in by[oa]]
            r0 = min((by["retry"][k]["i"] for k in com if by["retry"][k]["rounds"] > 1), default=10**9)
            late = [k for k in com if by["retry"][k]["i"] > r0]
            for k in late:
                r, o = by["retry"][k]["first_ok"], by[oa][k]["first_ok"]; i = by["retry"][k]["i"]
                key = "b" if r and not o else "c" if o and not r else "s"
                tot[(oa, key)] += 1; thirds[(oa, min(2, 3 * i // n))][key] += 1
                if i > ci: post[(oa, key)] += 1
            tot[(oa, "proved_r")] += sum(by["retry"][k]["proved"] for k in com); tot[(oa, "proved_o")] += sum(by[oa][k]["proved"] for k in com)
            tot[(oa, "opus_r")] += sum(by["retry"][k]["opus_ok"] for k in com); tot[(oa, "opus_o")] += sum(by[oa][k]["opus_ok"] for k in com)
            tot[(oa, "steps")] += len(com)
        if comp: print(f"{fn}: retry arm compacted at step index {ci} of {n} ({comp})")
for oa in ("offload", "offload_proof", "side"):
    if not tot[(oa, "steps")]: continue
    b, c = tot[(oa, "b")], tot[(oa, "c")]
    print(f"\nretry vs {oa}: {tot[(oa,'steps')]} paired steps; later steps {b + c + tot[(oa,'s')]}; first-try discordant retry-only {b} vs {oa}-only {c} (sign test p={sign_p(b, c):.4f})")
    print(f"  Opus-proved (any attempt): retry {tot[(oa,'opus_r')]} vs {oa} {tot[(oa,'opus_o')]}; proved incl. small-prover proof: retry {tot[(oa,'proved_r')]} vs {oa} {tot[(oa,'proved_o')]}")
    for t in range(3):
        x = thirds[(oa, t)]; print(f"  session third {t + 1}: retry-only {x['b']} vs {oa}-only {x['c']} (concordant {x['s']})")
    print(f"  after compaction (TheoremForPartners retry arm): retry-only {post[(oa,'b')]} vs {oa}-only {post[(oa,'c')]} (concordant {post[(oa,'s')]})")
