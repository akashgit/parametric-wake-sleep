"""Track B strict audit of Opus A8 proofs (or any recorded proofs): prefix + unchanged statement + proof, `#print axioms`,
banned tokens; standard axioms only.   python3 hunt_B_audit.py [--filter SUBSTR] -> runs/bp/hunt/B/audit_a8.jsonl"""
import concurrent.futures as cf, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B
P = {p["key"]: p for p in HC.load_problems()}
flt = sys.argv[sys.argv.index("--filter") + 1].split(",") if "--filter" in sys.argv else None
A = [json.loads(l) for l in open(os.path.join(HC.OUT, sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else "opus_a8.jsonl"))]
A = [r for r in A if r["ok"] and (flt is None or any(f in r["key"] for f in flt))]
def audit(r):
    p = P[r["key"]]
    banned = bool(B.S.BANNED.search(B.S.strip_comments(r["proof"])))
    src = p["prefix"] + "\n\n" + p["stmt"] + " :=" + r["proof"].rstrip() + f"\n\n#print axioms {p['name']}\n"
    rc, out = B.lean(src)
    errs = re.findall(r":\d+:\d+: error[^\n]*", out); sw = re.findall(r"declaration uses [`']sorry[`']", out)
    ax = re.search(r"depends on axioms: \[([^\]]*)\]", out); axs = [a.strip() for a in ax.group(1).split(",")] if ax else []
    std = {"propext", "Classical.choice", "Quot.sound"} | ({"choice"} if re.search(r"open\s+.*\bClassical\b", p["prefix"]) and not re.search(r"axiom\s+choice\b", p["prefix"]) else set())
    ok = rc == 0 and not errs and not sw and not banned and bool(ax) and set(axs) <= std
    if not ax and "does not depend on any axioms" in out: ok = rc == 0 and not errs and not sw and not banned; axs = []
    return dict(key=r["key"], ok=ok, axioms=axs, errors=errs[:2], sorry=len(sw), banned=banned, rounds=r["rounds"])
with cf.ThreadPoolExecutor(12) as ex: R = list(ex.map(audit, A))
with open(os.path.join(HC.OUT, "audit_a8.jsonl"), "a") as f:
    for x in R: f.write(json.dumps(x) + "\n")
print(sum(x["ok"] for x in R), "of", len(R), "pass the strict audit"); [print(x) for x in R if not x["ok"]]
