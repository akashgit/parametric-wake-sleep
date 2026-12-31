"""Track B, global practice (expert iteration on the benchmark itself): training data = the UNTRAINED prover's own verified proofs
of the problems it solved in the screen (no Opus, no reference proofs). Format exactly as every earlier trained prover:
prompt = the NOCOT prompt of the problem, response = "```lean4\n<stmt> :=<proof>\n```".

    python3 hunt_B_eidata.py OUT.jsonl SCREENFILE... [--per 4]
Up to --per distinct proofs per problem (shortest first). Problems with no verified proof contribute nothing.
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B

out = sys.argv[1]; files = [a for a in sys.argv[2:] if not a.startswith("--") and not re.fullmatch(r"\d+", a)]
PER = int(sys.argv[sys.argv.index("--per") + 1]) if "--per" in sys.argv else 4
P = {p["key"]: p for p in HC.load_problems()}
proofs = collections.defaultdict(set)
for fn in files:
    for l in open(fn):
        r = json.loads(l)
        for pr in r.get("passes", []): proofs[r["key"]].add(pr.strip("\n"))
rows = 0
with open(out, "w") as f:
    for k, prs in proofs.items():
        p = P[k]
        prompt = B.NOCOT.format(name=p["name"], code=(p["prefix"] + "\n\n" + p["stmt"] + " := by\n  sorry")[-8000:])
        for pr in sorted(prs, key=len)[:PER]:
            f.write(json.dumps(dict(prompt=prompt, response=f"```lean4\n{p['stmt']} :={pr.rstrip()}\n```", key=k), ensure_ascii=False) + "\n"); rows += 1
print(len(proofs), "problems,", rows, "rows ->", out)
