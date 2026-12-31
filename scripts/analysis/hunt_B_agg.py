"""Track B: aggregate prover screen files -> per-problem samples / passes.
    python3 hunt_B_agg.py FILE... [--keys-out FILE --max-pass K [--min-n N]]   (write keys with <= K passes, >= N samples)
"""
import json, sys, collections, glob

ko = sys.argv[sys.argv.index("--keys-out") + 1] if "--keys-out" in sys.argv else None
files = [a for a in sys.argv[1:] if a.endswith(".jsonl") and a != ko]


def agg(files):
    n = collections.Counter(); k = collections.Counter(); infra = collections.Counter()
    for fn in files:
        for l in open(fn):
            r = json.loads(l)
            if r.get("infra"): infra[r["key"]] += 1; continue
            n[r["key"]] += r["n"]; k[r["key"]] += r["npass_batch"]
    return n, k, infra


if __name__ == "__main__":
    n, k, infra = agg(files)
    print(len(n), "problems,", sum(n.values()), "samples; solved", sum(1 for x in n if k[x] > 0), "; infra chunks", sum(infra.values()))
    hist = collections.Counter(min(k[x], 9) for x in n); print("passes histogram (9 = 9+):", sorted(hist.items()))
    src = collections.defaultdict(lambda: [0, 0])
    for x in n: s = x.split("/")[0]; src[s][0] += 1; src[s][1] += k[x] > 0
    print({s: f"{v[1]}/{v[0]}" for s, v in src.items()})
    if "--keys-out" in sys.argv:
        K = int(sys.argv[sys.argv.index("--max-pass") + 1]); MN = int(sys.argv[sys.argv.index("--min-n") + 1]) if "--min-n" in sys.argv else 0
        sel = sorted(x for x in n if k[x] <= K and n[x] >= MN)
        open(sys.argv[sys.argv.index("--keys-out") + 1], "w").write("".join(x + "\n" for x in sel)); print(len(sel), "keys written")
