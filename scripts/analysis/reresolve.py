"""Order-free re-resolution of saved boards (1 Jan 2027; Lean only, no model calls; ledger #49).
fps.Theorem.resolve used a single pass in plan order, so a piece whose proof uses a lemma of a LATER plan could never count as verified.
This re-resolves saved boards with the order-free fixed point (fps.Theorem.resolve, now the default) and compares with the old pass
(fps.Theorem.resolve_ordered). A theorem that resolves only order-free gets the full compile (pieces in topological order), the strict
audit, and (separately) the kernel re-check.
    LEAN_REMOTE=... python3 scripts/analysis/reresolve.py loop|e0|trip|fin [--tids ...]
  -> runs/bp/reresolve.jsonl (one row per board), runs/bp/reresolve_solves.jsonl (rows with solved/src for kernel_recheck.py)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
WHICH = sys.argv[1]; _argv = list(sys.argv); sys.argv = [sys.argv[0], "report"]
import e1 as E1
F, B, T = E1.F, E1.B, E1.T
OUT, SOL = os.path.join(B.ROOT, "runs/bp/reresolve.jsonl"), os.path.join(B.ROOT, "runs/bp/reresolve_solves.jsonl")
jl = E1.jl
TIDS = [int(t) for t in (_argv[_argv.index("--tids") + 1].split(",") if "--tids" in _argv else []) if t]


def boards():
    """(label, tid, Theorem) for the saved boards of one family."""
    if WHICH == "loop":
        for tid in sorted(E1.ITEMS): yield "loop", tid, E1.board(tid)
    elif WHICH == "e0":
        R = os.path.join(B.ROOT, "runs/bp/rt/E0")
        tr = E1.e0_proofs([f"{R}/attack.jsonl", f"{R}/sweep_attack.jsonl", f"{R}/rollouts_all.jsonl"])
        allp = dict(tr)                                              # + base, base2, base3 rows
        for f in ("attack.jsonl", "attack_base2.jsonl", "attack_base3.jsonl"):
            for y in jl(f"{R}/{f}"):
                if y.get("arm") in ("base", "base2", "base3") and not y.get("infra"):
                    for p in y.get("proofs") or []:
                        allp.setdefault((y["tid"], y["lemma"]), [])
                        if p not in allp[(y["tid"], y["lemma"])]: allp[(y["tid"], y["lemma"])].append(p)
        for tid in sorted(E1.ITEMS):
            yield "e0_trained", tid, E1.board(tid, tr)
            yield "e0_trained+base", tid, E1.board(tid, allp)
    elif WHICH in ("trip", "fin"):
        d, arm = ("runs/bp/e2/trip", "T") if WHICH == "trip" else ("runs/bp/e2/fin", "FIN")
        st = {y["tid"]: y for y in jl(os.path.join(B.ROOT, d, arm, "status.jsonl")) if y.get("final")}
        D0 = F.D; F.D = os.path.join(B.ROOT, d)
        try:
            for tid in sorted(st):
                if TIDS and tid not in TIDS: continue
                yield f"{WHICH}_{st[tid].get('stop')}", tid, F.Theorem(arm, E1.ITEMS[tid])
        finally: F.D = D0


def main():
    done = {(y["family"], y["tid"]) for y in jl(OUT)}
    n_res = 0
    for lab, tid, th in boards():
        if TIDS and tid not in TIDS: continue
        if (lab, tid) in done: continue
        old = th.resolve_ordered(); new = th.resolve(search=False)       # the ordering question alone (the search re-check: search_recheck.py)
        rec = dict(family=lab, tid=tid, pieces=len(th.all_nodes()), verified_ordered=len([n for n in old if n != F.THM]),
                   verified_free=len([n for n in new if n != F.THM]), newly=[n for n in new if n not in old and n != F.THM],
                   resolves_ordered=F.THM in old, resolves_free=F.THM in new, via=new[F.THM][0] if F.THM in new else None)
        if F.THM in new and F.THM not in old:
            y = th.try_solve(); rec["compiles"] = bool(y.get("solved")); rec["compile_why"] = y.get("why")
            if y.get("solved"):
                why = th.audit(y); rec.update(audit_ok=not why, audit_why=why, via=y["via"], sources=y.get("sources"))
                with open(SOL, "a") as f: f.write(json.dumps(dict(tid=tid, family=lab, solved=True, audit_ok=not why, via=y["via"], src=y["src"])) + "\n")
        n_res += bool(rec["resolves_free"] and not rec["resolves_ordered"])
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"{lab:16s} t{tid:2d}: verified {rec['verified_ordered']} -> {rec['verified_free']} of {rec['pieces']}; resolves {rec['resolves_ordered']} -> "
              f"{rec['resolves_free']}" + (f"; compiles {rec.get('compiles')} audit {rec.get('audit_ok')} {rec.get('audit_why') or rec.get('compile_why') or ''}" if "compiles" in rec else ""), flush=True)
    print(f"{WHICH}: {n_res} boards resolve only order-free", flush=True)


if __name__ == "__main__":
    main()
