"""Re-check of board pieces whose proofs use a search tactic (exact? / apply?) (1 Jan 2027; Lean only, no model calls; ledger #50).
The piece check (bpwake.check) compiles a candidate after a context of sorry'd facts and rejects it only on an error or a sorry warning in
its own lines. A proof by `exact?`/`apply?` can close its goal with one of those facts without naming it (for a plan step, the earlier
steps of its plan are in the context whether proved or not), so the board records no dependency and counts the piece as verified, and
the search can then fail in the solve file, where that fact is absent (t1, t5: ledger #49).
    LEAN_REMOTE=... python3 scripts/analysis/search_recheck.py count loop|trip|fin [--tids 1,5]
        every verified piece whose proof uses exact?/apply? (hint and rw? counted apart): (i) the tactic the search finds in the check
        context (the "Try this" line) and the board pieces it names; (ii) does the piece compile in its assembled file (file prefix +
        its recorded dependency closure with proofs, dependencies first + the piece; as fps.Theorem.build_src/try_solve)?
        -> runs/bp/search_recheck.jsonl
    LEAN_REMOTE=... python3 scripts/analysis/search_recheck.py fix loop --tids 1,5
        (a) replace each search call by the tactic it found, recompute the dependencies from the names, and, if they are all verified,
        compile the piece in its assembled file and try the theorem's solve (full compile + strict audit) with the replaced proof.
        -> runs/bp/search_fix.jsonl (+ runs/bp/search_fix_solves.jsonl rows with solved/src for kernel_recheck.py)
    LEAN_REMOTE=... python3 scripts/analysis/search_recheck.py rule loop|trip|fin [--tids ...]
        the board under the new rule (fps.Theorem.recheck_search: every exact?/apply? proof a resolution would use is compiled in its
        assembled file; a failing one is dropped and the next alternative tried, to a fixed point): verified pieces and resolution before
        and after, with the pieces lost through dependence on a dropped one. -> runs/bp/search_rule.jsonl (board rows),
        runs/bp/search_rule_checks.jsonl (the re-check cache; resumable)"""
import collections, concurrent.futures as cf, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE, WHICH = sys.argv[1], sys.argv[2]; _argv = list(sys.argv); sys.argv = [sys.argv[0], "report"]
import e1 as E1
F, B, T = E1.F, E1.B, E1.T
jl = E1.jl
OUT = os.path.join(B.ROOT, "runs/bp/search_recheck.jsonl"); FIX = os.path.join(B.ROOT, "runs/bp/search_fix.jsonl")
FIXS = os.path.join(B.ROOT, "runs/bp/search_fix_solves.jsonl")
TIDS = [int(t) for t in (_argv[_argv.index("--tids") + 1].split(",") if "--tids" in _argv else []) if t]
SEARCH = re.compile(r"(?<![\w'.])(exact\?|apply\?)")                      # the two the rule is about
OTHER = re.compile(r"(?<![\w'.])(rw\?|hint|library_search|rw_search)(?![\w'])")
TRY = re.compile(r"Try th(?:is|ese):\s*\n?((?:[ \t]*\[apply\][^\n]*\n?|[ \t]+[^\n]*\n?)+)")


def boards():
    if WHICH == "loop":
        for tid in sorted(E1.ITEMS): yield "loop", tid, E1.board(tid)
    elif WHICH in ("trip", "fin"):
        d, arm = ("runs/bp/e2/trip", "T") if WHICH == "trip" else ("runs/bp/e2/fin", "FIN")
        st = {y["tid"]: y for y in jl(os.path.join(B.ROOT, d, arm, "status.jsonl")) if y.get("final")}
        D0 = F.D; F.D = os.path.join(B.ROOT, d)
        try:
            for tid in sorted(st): yield WHICH, tid, F.Theorem(arm, E1.ITEMS[tid])
        finally: F.D = D0


def closure_src(th, RS, n, proof=None, deps=None):
    """file prefix + the recorded dependency closure of n (proofs included, dependencies first) + n itself -> (head, src, piece line range)."""
    lib, tp, t, r = F.tinfo(th.x); order, vis = [], set()
    def topo(m):
        if m in vis: return
        vis.add(m)
        for d in (RS[m][2] if m != n or deps is None else deps): topo(d)
        order.append(m)
    topo(n)
    head = tp + "\n\n"; src = head; line = head.count("\n") + 1; rng = None
    for m in order:
        p = proof if (m == n and proof is not None) else RS[m][1]
        blk = th.stmt(m) + " :=" + p.rstrip() + "\n\n"
        if m == n: rng = (line, line + blk.count("\n") - 1)
        src += blk; line += blk.count("\n")
    return head, src, rng


def compiles(head, src, rng):
    rc, o = B.lean(src)
    if o == "error: timeout" or o.startswith("error: ssh"): return None, o[:200]
    errs = T.errors_after(o, head.count("\n") + 1)
    sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= head.count("\n") + 1]
    if rc == 0 and not errs and not sor and not o.startswith("error:"): return True, ""
    return False, "; ".join(e[:200] for _, e in errs[:2]) + (f" [{len(sor)} sorry warnings]" if sor else "") or o[-200:]


def check_ctx(th, RS, n):
    """the context the piece was checked in: fps practice = ctx(n, verified pieces) for prover proofs, ctx(n) for frontier proofs."""
    return th.ctx(n, set(RS))[1] if RS[n][0] == "prover" else th.ctx(n)[1]


def suggestions(th, RS, n, proof):
    """compile the piece in its check context -> (ok, [suggested tactic per Try-this message, in order])."""
    c = check_ctx(th, RS, n); rc, o = B.lean(c + "\n\n" + th.stmt(n) + " :=" + proof.rstrip() + "\n")
    if o == "error: timeout" or o.startswith("error: ssh"): return None, []
    errs = T.errors_after(o, c.count("\n") + 3)
    out = []
    for m in TRY.finditer(o):
        first = [l.strip() for l in m.group(1).split("\n") if l.strip()]
        sug = re.sub(r"^\[apply\]\s*", "", first[0]) if first else ""
        k = 1                                                   # a suggestion can wrap onto indented continuation lines
        while k < len(first) and not first[k].startswith("[apply]"): sug += " " + first[k]; k += 1
        out.append(sug)
    return (rc == 0 and not errs), out


def one_count(lab, tid, th, RS, n):
    p = RS[n][1]; pc = B.S.strip_comments(p)
    tac = sorted(set(SEARCH.findall(pc))); other = sorted(set(OTHER.findall(pc)))
    ok_ctx, sug = suggestions(th, RS, n, p)
    nodes = th.all_nodes(); named = sorted({m for s in sug for m in nodes if m != n and F.uses(m, s)})
    head, src, rng = closure_src(th, RS, n); ok_asm, why = compiles(head, src, rng)
    return dict(family=lab, tid=tid, piece=n, source=RS[n][0], tactics=tac, other=other, n_calls=len(SEARCH.findall(pc)), deps=RS[n][2],
                ok_check_ctx=ok_ctx, suggestions=sug, names_board=named, hidden=[m for m in named if m not in RS[n][2]],
                hidden_unverified=[m for m in named if m not in RS[n][2] and m not in RS], compiles_assembled=ok_asm, why=why[:300], proof=p)


def count():
    done = {(y["family"], y["tid"], y["piece"]) for y in jl(OUT)}
    jobs = []
    for lab, tid, th in boards():
        if TIDS and tid not in TIDS: continue
        RS = th.resolve(search=False) if 'search' in F.Theorem.resolve.__code__.co_varnames else th.resolve()
        for n in RS:
            if n != F.THM and SEARCH.search(B.S.strip_comments(RS[n][1] or "")) and (lab, tid, n) not in done: jobs.append((lab, tid, th, RS, n))
    print(f"{len(jobs)} pieces to re-check", flush=True)
    with cf.ThreadPoolExecutor(int(os.environ.get("RC_PAR", "14"))) as ex:
        for rec in ex.map(lambda j: one_count(*j), jobs):
            with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
            print(f"{rec['family']} t{rec['tid']:2d} {rec['piece'][-45:]:45s} {rec['source']:6s} assembled={rec['compiles_assembled']} "
                  f"check_ctx={rec['ok_check_ctx']} hidden={rec['hidden']} {rec['why'][:100] if not rec['compiles_assembled'] else ''}", flush=True)
    summary()


def summary():
    R = {}
    for y in jl(OUT): R[(y["family"], y["tid"], y["piece"])] = y
    for fam in sorted({k[0] for k in R}):
        rows = [y for k, y in R.items() if k[0] == fam]
        c = collections.Counter()
        for y in rows:
            c["pieces"] += 1; c["fail_assembled"] += y["compiles_assembled"] is False; c["infra"] += y["compiles_assembled"] is None
            c["hidden_dep"] += bool(y["hidden"]); c["hidden_unverified"] += bool(y["hidden_unverified"])
            c["fail_and_hidden"] += (y["compiles_assembled"] is False and bool(y["hidden"]))
            c["fail_no_suggestion_name"] += (y["compiles_assembled"] is False and not y["hidden"])
        print(fam, dict(c), "theorems with a failing piece:", sorted({y["tid"] for y in rows if y["compiles_assembled"] is False}), flush=True)


def replace_calls(proof, sug):
    """replace the k-th exact?/apply? by the k-th suggested tactic (indentation kept; a suggestion is one line after unwrapping)."""
    it = iter(sug); miss = []
    def sub(m):
        try: return next(it)
        except StopIteration: miss.append(m.group(0)); return m.group(0)
    return SEARCH.sub(sub, proof), not miss


def fix():
    for lab, tid, th in boards():
        if tid not in TIDS: continue
        RS = th.resolve(search=False) if 'search' in F.Theorem.resolve.__code__.co_varnames else th.resolve(); pid = RS[F.THM][0] if F.THM in RS else None
        bad = [n for n in RS if n != F.THM and SEARCH.search(B.S.strip_comments(RS[n][1] or ""))]
        need = set()
        if pid:
            def mark(m):
                if m in need: return
                need.add(m); [mark(d) for d in RS[m][2]]
            [mark(d) for d in RS[F.THM][2]]
        for n in [m for m in bad if m in need]:
            p = RS[n][1]; ok_ctx, sug = suggestions(th, RS, n, p); p2, full = replace_calls(p, sug)
            deps2 = [m for m in th.all_nodes() if m != n and F.uses(m, p2)]
            rec = dict(family=lab, tid=tid, piece=n, plan=pid, suggestions=sug, all_replaced=full, proof_new=p2, deps_new=deps2,
                       deps_unverified=[m for m in deps2 if m not in RS])
            if full and not rec["deps_unverified"]:
                head, src, rng = closure_src(th, RS, n, p2, deps2); ok, why = compiles(head, src, rng); rec.update(compiles_assembled=ok, why=why[:300])
                if ok:                                          # try the theorem's solve with the replaced proof (in memory; the board is not written)
                    th.PP[n] = [p2] + [q for q in th.PP.get(n, []) if q != p]
                    y = th.try_solve(); rec.update(solved=bool(y.get("solved")), solve_why=y.get("why"))
                    if y.get("solved"):
                        why = th.audit(y); rec.update(audit_ok=not why, audit_why=why, sources=y.get("sources"), via=y["via"])
                        with open(FIXS, "a") as f: f.write(json.dumps(dict(tid=tid, family=lab, solved=True, audit_ok=not why, via=y["via"], src=y["src"])) + "\n")
            with open(FIX, "a") as f: f.write(json.dumps(rec) + "\n")
            print(json.dumps({k: v for k, v in rec.items() if k != "proof_new"})[:1500], flush=True)


# --subst (1 Jan ~21:10): the rule with substitution first (fps.Theorem.recheck_search substitutes each search call by the tactic Lean reports
# in the full check context, recording the pieces it names); separate output files, the first rule run is kept.
SUBST = "--subst" in _argv
RULE = os.path.join(B.ROOT, "runs/bp/search_rule_subst.jsonl" if SUBST else "runs/bp/search_rule.jsonl")
RULEC = os.path.join(B.ROOT, "runs/bp/search_rule_checks.jsonl"); RULES = os.path.join(B.ROOT, "runs/bp/search_rule_subst_cache.jsonl")


def rule():
    _w = F.W; lk = __import__("threading").Lock()
    def W(path, rec):                                    # the re-check cache goes to runs/bp, never into the saved run's folder
        if path.endswith("search_recheck.jsonl"):
            with lk, open(RULEC, "a") as f: f.write(json.dumps(dict(rec, family=WHICH)) + "\n")
        elif path.endswith("search_subst.jsonl"):
            with lk, open(RULES, "a") as f: f.write(json.dumps(dict(rec, family=WHICH)) + "\n")
        else: _w(path, rec)
    F.W = W
    cache = {}
    for y in jl(RULEC):
        if y.get("family") == WHICH: cache[(y["tid"], y["key"])] = y["ok"]
    done = {(y["family"], y["tid"]) for y in jl(RULE)}
    def one(b):
        lab, tid, th = b
        old = th.resolve(search=False)
        th.srch.update({k: v for (t_, k), v in cache.items() if t_ == tid})
        if hasattr(th, "subst"):
            if SUBST: th.subst.update({y["key"]: y["proof"] for y in jl(RULES) if y.get("family") == WHICH and y["tid"] == tid})
            else: th._option = lambda n, src, p, deps, nodes, chk: (src, p, deps)        # the first rule run: no substitution
        new = th.recheck_search()
        lost = [n for n in old if n != F.THM and n not in new]
        srch_lost = [n for n in lost if SEARCH.search(B.S.strip_comments(old[n][1] or ""))]
        nsub = sum(1 for v in getattr(th, "subst", {}).values() if v) if SUBST else 0
        rec = dict(family=lab, tid=tid, substituted=nsub, verified_old=len([n for n in old if n != F.THM]), verified_new=len([n for n in new if n != F.THM]),
                   lost=lost, lost_search=srch_lost, lost_by_dependence=[n for n in lost if n not in srch_lost],
                   resolves_old=F.THM in old, resolves_new=F.THM in new, checks=len(th.srch), checks_failed=sum(1 for v in th.srch.values() if not v))
        with lk, open(RULE, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"{lab} t{tid:2d}: verified {rec['verified_old']} -> {rec['verified_new']} (search {len(srch_lost)}, by dependence {len(rec['lost_by_dependence'])}); "
              f"resolves {rec['resolves_old']} -> {rec['resolves_new']}; {rec['checks']} checks, {rec['checks_failed']} failed", flush=True)
        return rec
    bs = [b for b in boards() if (not TIDS or b[1] in TIDS) and (b[0], b[1]) not in done]
    with cf.ThreadPoolExecutor(int(os.environ.get("RC_PAR", "5"))) as ex: list(ex.map(one, bs))
    R = {}
    for y in jl(RULE): R[(y["family"], y["tid"])] = y
    rows = [y for k, y in R.items() if k[0].startswith(WHICH)]
    print(f"{WHICH}: {len(rows)} boards; verified {sum(y['verified_old'] for y in rows)} -> {sum(y['verified_new'] for y in rows)} "
          f"(search proofs dropped {sum(len(y['lost_search']) for y in rows)}, lost by dependence {sum(len(y['lost_by_dependence']) for y in rows)}); "
          f"resolving {sorted(y['tid'] for y in rows if y['resolves_old'])} -> {sorted(y['tid'] for y in rows if y['resolves_new'])}", flush=True)


FINC = os.path.join(B.ROOT, "runs/bp/fin_ctx_audit.jsonl")
ANYSEARCH = re.compile(r"(?<![\w'.])(exact\?|apply\?|rw\?|hint|library_search|rw_search)(?![\w'])")


def fincheck():
    """(1 Jan ~21:30) the finish move's prover attacks and direct frontier calls were checked in th.ctx(n), which shows EVERY board fact,
    proved or not. Every proof the finish move produced (phase 'fin' prover rows; frontier entries by fin_opus) is listed with: search
    tactics used; board pieces it names (textually, and after substitution); which of those are unproved; whether the board counts it
    under the substitute-then-re-check rule (and, if so, that everything it names is proved); and, when everything it names is proved,
    whether it compiles in its assembled file (file prefix + dependency closure + the proof), for search and non-search proofs alike."""
    _w = F.W; lk = __import__("threading").Lock()
    def W(path, rec):
        if path.endswith("search_recheck.jsonl"):
            with lk, open(RULEC, "a") as f: f.write(json.dumps(dict(rec, family="fin")) + "\n")
        elif path.endswith("search_subst.jsonl"):
            with lk, open(RULES, "a") as f: f.write(json.dumps(dict(rec, family="fin")) + "\n")
        else: _w(path, rec)
    F.W = W
    done = {(y["tid"], y["piece"], y["proof"]) for y in jl(FINC)}
    for lab, tid, th in boards():
        if TIDS and tid not in TIDS: continue
        th.srch.update({y["key"]: y["ok"] for y in jl(RULEC) if y.get("family") == "fin" and y["tid"] == tid})
        th.subst.update({y["key"]: y["proof"] for y in jl(RULES) if y.get("family") == "fin" and y["tid"] == tid})
        RS = th.recheck_search(); nodes = th.all_nodes(); items = []
        for n, recs in th.REC.items():
            for y in recs:
                if y.get("phase") == "fin" and not y.get("carried"):
                    for p in y.get("proofs") or []: items.append((n, "fin prover " + ",".join(f"{k}:{v}" for k, v in (y.get("byok") or {}).items()), p))
        for n, L in th.tt["asm"].items():
            for a in L:
                if a.get("by") == "fin_opus" and a.get("kind") == "prove": items.append((n, "fin frontier (direct)", a["proof"]))
        def one(it):
            n, who, p = it; pc = B.S.strip_comments(p); srch = sorted(set(ANYSEARCH.findall(pc)))
            named = [m for m in nodes if m != n and F.uses(m, p)]
            p2 = th.subst.get(F._sh(n, p)) if srch else None
            named2 = [m for m in nodes if m != n and F.uses(m, p2)] if p2 else named
            counted = n in RS and RS[n][1] in (p, p2)
            rec = dict(family=lab, tid=tid, piece=n, supplier=who, search=srch, named=named, substituted=bool(p2), named_after_subst=named2,
                       unproved_named=[m for m in named2 if m not in RS], counted=counted,
                       counted_ok=(not counted) or all(d in RS for d in RS[n][2]), proof=p)
            if not rec["unproved_named"]:
                q = p2 or p; head, src, rng = closure_src(th, RS, n, q, named2); ok, why = compiles(head, src, rng); rec.update(compiles_assembled=ok, why=why[:300])
            return rec
        todo = [it for it in items if (tid, it[0], it[2]) not in done]
        with cf.ThreadPoolExecutor(12) as ex:
            for rec in ex.map(one, todo):
                with open(FINC, "a") as f: f.write(json.dumps(rec) + "\n")
                print(f"fin t{tid:2d} {rec['piece'][-38:]:38s} {rec['supplier'][:22]:22s} search={rec['search']} subst={rec['substituted']} "
                      f"unproved_named={[m[-25:] for m in rec['unproved_named']]} counted={rec['counted']} ok={rec['counted_ok']} "
                      f"assembled={rec.get('compiles_assembled')} {rec.get('why', '')[:80] if rec.get('compiles_assembled') is False else ''}", flush=True)
    R = [y for y in jl(FINC)]
    c = collections.Counter()
    for y in R:
        c["proofs"] += 1; c["search"] += bool(y["search"]); c["search_substituted"] += y["substituted"]
        c["names_unproved"] += bool(y["unproved_named"]); c["nonsearch_names_unproved"] += (not y["search"] and bool(y["unproved_named"]))
        c["counted"] += y["counted"]; c["counted_but_dep_unproved"] += not y["counted_ok"]
        c["assembled_fail"] += y.get("compiles_assembled") is False; c["assembled_fail_nonsearch"] += (y.get("compiles_assembled") is False and not y["search"])
    print("fin proofs:", dict(c), flush=True)


if __name__ == "__main__":
    {"count": count, "fix": fix, "summary": summary, "rule": rule, "fincheck": fincheck}[MODE]()
