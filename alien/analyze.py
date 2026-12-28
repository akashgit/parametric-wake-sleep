"""Summarise lab results as a markdown table (solve rate by depth) plus tactic usage of the successful proofs.

    python analyze.py LABEL=FILE.jsonl [LABEL=FILE.jsonl ...] [--lenient]
"""
import collections, json, re, sys


def load(p):
    return {json.loads(l)["name"]: json.loads(l) for l in open(p)}


def main():
    pairs = [a.split("=", 1) for a in sys.argv[1:] if "=" in a]
    key = "ok_lenient" if "--lenient" in sys.argv else "ok"
    depths = set(); rows = []
    for lab, p in pairs:
        R = load(p); by = collections.defaultdict(lambda: [0, 0]); tac = collections.Counter(); nproof = 0
        for r in R.values():
            by[r["depth"]][0] += 1; by[r["depth"]][1] += r.get(key, r["ok"]); depths.add(r["depth"])
            for pr in r.get("proofs", [])[:1]:
                nproof += 1
                for t in ["simp", "rw", "calc", "have", "exact"]:
                    if re.search(r"\b" + t + r"\b", pr): tac[t] += 1
        rows.append((lab, by, tac, nproof))
    ds = sorted(depths)
    print("| arm | " + " | ".join(f"d{d}" for d in ds) + " | all | tactics in solved (simp/rw/calc/have) |")
    print("|---" * (len(ds) + 3) + "|")
    for lab, by, tac, n in rows:
        cells = [f"{by[d][1]}/{by[d][0]}" if by[d][0] else "-" for d in ds]
        tot = sum(v[0] for v in by.values()); ok = sum(v[1] for v in by.values())
        t = "/".join(str(tac[x]) for x in ["simp", "rw", "calc", "have"]) + f" of {n}"
        print(f"| {lab} | " + " | ".join(cells) + f" | {ok}/{tot} | {t} |")


if __name__ == "__main__":
    main()
