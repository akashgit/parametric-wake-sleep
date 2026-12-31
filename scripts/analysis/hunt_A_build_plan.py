"""Track A: plan-context variant of a candidate (criterion 2 made explicit): the candidate's own context + a comment before the lemma
with the whole plan it belongs to (all statements of its ladder or sub-ladder, and Opus's assembly proof of the parent from them),
in the same format as the one used by hand for the first confirmed item (con1 heckeAction_mul_norm_mul_eq_zero_step2_step1).
    python3 scripts/analysis/hunt_A_build_plan.py ID [ID ...]   (ID of a clean / nev / extra / stuck candidate in cands.jsonl)
    --test : rebuild the plan record of the first item and compare with the stored one, write nothing.
-> appends records with id "plan|" + (ID without its src| prefix for nev/extra/stuck, ID itself for clean) to cands.jsonl, prints ids."""
import json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
C = {c["id"]: c for c in jl(f"{A}/cands.jsonl")}


def plan_ctx(c):
    rd = os.path.join(B.ROOT, "runs/bp", c["run"]); tasks, order, I, fb, key, _ = T.load(rd); TK = {key(t): t for t in tasks}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}; T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    root = c["key"].split("##")[0]; nm = c["step"]
    if "##" in c["key"]:
        ps = c["key"].split("##")[1]; s2 = T2[(root, ps)]; steps = s2["steps"]; j = [n for n, _ in L[root]["steps"]].index(ps)
        pstmt = L[root]["steps"][j][1]; k = [n for n, _ in steps].index(nm)
        txt = ("\n\n/- THE PLAN this lemma belongs to (for reference only; these are NOT available as facts):\n"
               f"The theorem is proved from a ladder of steps; its step `{ps}` is proved from the sub-steps below, of which the lemma you must "
               f"prove is the {ORD[k]}.\n\nSub-steps of step {j + 1} (statements):\n" + "\n\n".join(s for _, s in steps)
               + f"\n\nProof of step {j + 1} from its sub-steps:\n" + pstmt + " :=" + s2["assembly"].rstrip() + "\n-/")
    else:
        steps = L[root]["steps"]; k = [n for n, _ in steps].index(nm); t = TK[root]
        txt = ("\n\n/- THE PLAN this lemma belongs to (for reference only; these are NOT available as facts):\n"
               f"The theorem `{T.short(t['name'])}` is proved from the ladder of steps below, of which the lemma you must prove is the {ORD[k]}.\n\n"
               "Steps (statements):\n" + "\n\n".join(s for _, s in steps)
               + "\n\nProof of the theorem from its steps:\n" + t["stmt"] + " :=" + L[root]["assembly"].rstrip() + "\n-/")
    return c["ctx"] + txt


if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--test" in sys.argv:
        c = C[ids[0]]; p = C["plan|" + ids[0]]; new = plan_ctx(c)
        print("identical" if new == p["ctx"] else f"DIFFERENT (len {len(new)} vs {len(p['ctx'])})")
        if new != p["ctx"]:
            i = next(i for i, (a, b) in enumerate(zip(new, p["ctx"])) if a != b); print(repr(new[i - 200:i + 200])); print(repr(p["ctx"][i - 200:i + 200]))
        sys.exit()
    out = []
    for i in ids:
        c = C[i]; pid = "plan|" + (i.split("|", 1)[1] if c["src"] in ("nev", "extra", "stuck", "retr") else i)
        print(pid)
        if pid in C: continue
        r = dict(c); r.update(id=pid, src="plan", ctx=plan_ctx(c), plan_of=i); out.append(r)
    with open(f"{A}/cands.jsonl", "a") as f:
        for r in out: f.write(json.dumps(r) + "\n")
