"""E0 robustness audit (approved 1 Jan 2027 ~23:00; Lean only, no model calls; ledger #54). Two questions:
  (1) Do E0's successes compose? Every success of every arm (open + held-out evaluation lemmas, rows pooled) is re-checked from its
      stored proofs (attack.jsonl keeps at most 3 accepted proofs per row, the shortest; so the audit is lemma-level: per-try rates cannot
      be recomputed) in two contexts, reported side by side:
        CONDITIONAL  E0's own check context: the file prefix + the earlier steps of the lemma's plan as sorry'd hypotheses, proved or not
                     (a valid conditional metric that need not compose);
        COMPOSABLE   the file prefix + ONLY the pieces verified on the final board under the substitute-then-re-check rule (ledger #50;
                     the loop boards' rule caches runs/bp/search_rule_checks.jsonl / search_rule_subst_cache.jsonl), same order.
      E0's strict checker both times (e0.check: no error and no sorry warning in the candidate's lines, and `#print axioms` lists only
      propext / Classical.choice / Quot.sound). A library-search call (exact? / apply?) that passes in the COMPOSABLE context can use only
      library lemmas or verified pieces; each is also replaced by Lean's 'Try this' term and the replaced proof re-checked there (when the
      calls have no unique closing suggestion, the compiled search proof stands, as the rule's fallback to the assembled file does).
      A success that does not compose is attributed: its failing proofs name an unproved board piece in their text; or their search call,
      substituted in E0's own context, names one; or neither.
  (2) A common floor. Every evaluation lemma gets the same fixed tactic portfolio (the review's revisit.py lines 3-5 plus bare exact?):
      exact? | simp <;> exact? | simp_all <;> exact? | intros <;> exact? | constructor <;> exact? | symm <;> exact? | ext <;> exact? |
      apply? <;> aesop, each alone, under `set_option maxHeartbeats 200000 in`, in both contexts; a proof that inserts sorry is rejected
      (the checker's sorry-warning rule). Then trained vs base is recomputed over that floor (report).
    LEAN_REMOTE=rhbuild.minic E0_LEAN_HOSTS_FILE=runs/bp/rt/E0/audit/hosts.txt python3 scripts/analysis/e0_audit.py run [--par 40] [--tids ..]
    python3 scripts/analysis/e0_audit.py report
  -> runs/bp/rt/E0/audit/lemmas.jsonl (one row per evaluation lemma), audit/board_rs.json (the verified sets), audit/check_cache.jsonl"""
import collections, concurrent.futures as cf, hashlib, json, math, os, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
import e0 as E0
sys.argv = _argv
F, B, T = E0.F, E0.B, E0.T
OUT = os.path.join(E0.OUT, "audit"); os.makedirs(OUT, exist_ok=True)
LEM = os.path.join(OUT, "lemmas.jsonl"); RSF = os.path.join(OUT, "board_rs.json")
E0.CACHE_F = os.path.join(OUT, "check_cache.jsonl"); E0.CACHE.clear()
RULEC = os.path.join(B.ROOT, "runs/bp/search_rule_checks.jsonl"); RULES = os.path.join(B.ROOT, "runs/bp/search_rule_subst_cache.jsonl")
PORT = ["exact?", "simp <;> exact?", "simp_all <;> exact?", "intros <;> exact?", "constructor <;> exact?", "symm <;> exact?", "ext <;> exact?",
        "apply? <;> aesop"]
HB = "set_option maxHeartbeats 200000 in\n"
SEARCH = F.SEARCH_TAC; TRY = F.TRY_MSG; jl = E0.jl; lock = threading.Lock()
ARMS = ("base", "A", "A0", "As", "B", "C", "D", "E", "Aw")
key = lambda p: hashlib.sha1(E0._cnorm(p).encode()).hexdigest()[:16]


# ------------------------------------------------------------------ verified sets under the rule (no Lean calls when the caches are full)
def board_rs(tids):
    if os.path.exists(RSF):
        R = {int(k): v for k, v in json.load(open(RSF)).items()}
        if all(t in R for t in tids): return R
    _w = F.W
    def W(path, rec):                                   # never write into the saved loop's folder
        if path.endswith("search_recheck.jsonl"):
            with lock, open(RULEC, "a") as f: f.write(json.dumps(dict(rec, family="loop")) + "\n")
        elif path.endswith("search_subst.jsonl"):
            with lock, open(RULES, "a") as f: f.write(json.dumps(dict(rec, family="loop")) + "\n")
        else: _w(path, rec)
    F.W = W
    C = [y for y in jl(RULEC) if y.get("family") == "loop"]; S_ = [y for y in jl(RULES) if y.get("family") == "loop"]
    R = {}
    for tid in tids:
        th = F.Theorem("loop", E0.ITEMS[tid])
        th.srch.update({y["key"]: y["ok"] for y in C if y["tid"] == tid}); th.subst.update({y["key"]: y["proof"] for y in S_ if y["tid"] == tid})
        RS = th.recheck_search()
        R[tid] = sorted(n for n in RS if n != F.THM)
    F.W = _w
    json.dump(R, open(RSF, "w"))
    return R


def vctx(th, RS, n):
    """ctx(n) with ONLY verified pieces as facts (as search_reattack.vctx)."""
    lib, tp, t, r = F.tinfo(th.x); nd = th.tt["nodes"][n]; p = th.P(nd["plan"]); g = nd["step"]
    lst = th.tt["order"].get(g, []); pre = lst if n == g else lst[:lst.index(n)]
    facts = p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": facts = [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]] + facts
    keep = [m for m in dict.fromkeys(facts + pre) if m in RS and m != n]
    return tp + ("\n\n" + "\n\n".join(th.stmt(m) + " := by\n  sorry" for m in keep) if keep else ""), keep


def substitute(name, stmt, ctx, proof):
    """-> (replaced proof or "", note, the suggestions' text, number of suggestions). Lean's 'Try this' per search call, one closing suggestion each."""
    pc = B.S.strip_comments(proof)
    rc, o = E0.lean_multi(ctx + "\n\n" + stmt + " :=" + pc.rstrip() + "\n")
    if o == "error: timeout" or o.startswith("error: ssh"): return None
    sug = []
    for m in TRY.finditer(o):
        ls = [l.strip() for l in m.group(1).split("\n") if l.strip()]
        s_ = re.sub(r"^\[apply\]\s*", "", ls[0]) if ls else ""; k = 1
        while k < len(ls) and not ls[k].startswith("[apply]"): s_ += " " + ls[k]; k += 1
        sug.append(s_)
    ncall = len(SEARCH.findall(pc))
    if len(sug) != ncall or any("?_" in s_ or "Remaining subgoals" in s_ for s_ in sug):
        return "", f"{len(sug)} closing suggestions for {ncall} calls", " ".join(sug), len(sug)
    it = iter(sug); p2 = SEARCH.sub(lambda m: next(it), pc)
    r = E0.check(name, stmt, ctx, [p2])[0]
    if r is None: return None
    return (p2 if r[0] else ""), ("; ".join(sug)[:400] if r[0] else "replaced proof fails: " + r[1]), " ".join(sug), len(sug)


# ------------------------------------------------------------------ run
def stored():
    """(tid, lemma) -> {arm: {"c", "n", "proofs": [...]}} pooled over rows (a redo's proofs add to the first pass's)."""
    S = collections.defaultdict(dict)
    for y in jl(os.path.join(E0.OUT, "attack.jsonl")):
        if y.get("infra") or y["arm"] not in ARMS: continue
        k = (y["tid"], y["lemma"]); o = S[k].get(y["arm"])
        if o is None: S[k][y["arm"]] = dict(c=y["c"], n=y["n"], proofs=list(y.get("proofs") or []))
        else: o["c"] += y["c"]; o["n"] += y["n"]; o["proofs"] += [p for p in (y.get("proofs") or []) if p not in o["proofs"]]
    return S


def run():
    Bd = E0.load_boards(); tids = {int(t) for t in B.arg("--tids", "").split(",") if t}; E0.load_cache()
    ev = [(tid, x) for tid, x in E0.eval_lemmas(Bd, tids or None)]
    R = board_rs(sorted({t for t, _ in ev}))
    print(f"{len(ev)} evaluation lemmas on {len(R)} boards; verified pieces under the rule: {sum(len(v) for v in R.values())}", flush=True)
    S = stored(); done = {(y["tid"], y["lemma"]) for y in jl(LEM)}
    TH = {t: F.Theorem("loop", E0.ITEMS[t]) for t in R}
    todo = [(t, x) for t, x in ev if (t, x["name"]) not in done]
    print(f"{len(todo)} to run", flush=True)

    def one(job):
        tid, x = job; n, st, c = x["name"], x["stmt"], x["ctx"]; th = TH[tid]; RS = set(R[tid]); t0 = time.time()
        vc, keep = vctx(th, RS, n)
        nodes = set(th.all_nodes()); unproved = {m for m in nodes if m not in RS and m != n and m != F.THM}
        arms = S.get((tid, n), {})
        P = {}
        for a, v in arms.items():
            for p in v["proofs"]: P.setdefault(key(p), p)
        ks = sorted(P)
        with cf.ThreadPoolExecutor(3) as ex:
            f1 = ex.submit(E0.check_cached, n, st, vc, [P[k] for k in ks]) if ks else None
            f2 = ex.submit(E0.check_cached, n, HB + st, c, [" by\n  " + t for t in PORT])
            f3 = ex.submit(E0.check_cached, n, HB + st, vc, [" by\n  " + t for t in PORT])
            r1 = f1.result() if f1 else []; r2 = f2.result(); r3 = f3.result()
        if any(v is None for v in list(r1) + list(r2) + list(r3)):
            print(f"t{tid} {n[-40:]}: lean unavailable, later", flush=True); return
        rows = []
        for k, (ok, why) in zip(ks, r1):
            p = P[k]; srch = bool(SEARCH.search(B.S.strip_comments(p)))
            txt = sorted(m for m in unproved if re.search(r"(?<![\w'.])" + re.escape(m) + r"(?![\w'])", p))
            row = dict(key=k, proof=p, search=srch, comp_ok=ok, comp_why=why, names_unproved=txt,
                       arms=sorted(a for a, v in arms.items() if p in v["proofs"]))
            if srch:
                s = substitute(n, st, vc if ok else c, p)
                if s is not None:
                    row["subst_ctx"] = "composable" if ok else "conditional"; row["subst"] = s[0]; row["subst_note"] = s[1][:300]; row["search_ran"] = s[3] > 0
                    row["subst_unproved"] = sorted(m for m in unproved if re.search(r"(?<![\w'.])" + re.escape(m) + r"(?![\w'])", s[2]))
            rows.append(row)
        rec = dict(tid=tid, lemma=n, status=x["status"], heldout=x["heldout"], n_facts_cond=len(re.findall(r"^(?:theorem|lemma)\s", c[len(F.tinfo(th.x)[1]):], re.M)),
                   n_facts_comp=len(keep), proofs=rows, port_cond=[bool(v[0]) for v in r2], port_comp=[bool(v[0]) for v in r3],
                   arms={a: dict(c=v["c"], n=v["n"], keys=[key(p) for p in v["proofs"]]) for a, v in arms.items()}, secs=round(time.time() - t0))
        with lock, open(LEM, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"t{tid} {n[-44:]} {x['status']}{' held-out' if x['heldout'] else ''}: stored {len(ks)} comp-ok {sum(1 for r in rows if r['comp_ok'])} | "
              f"portfolio cond {sum(rec['port_cond'])} comp {sum(rec['port_comp'])} | {rec['secs']}s", flush=True)

    with cf.ThreadPoolExecutor(B.arg("--par", 40)) as ex: list(ex.map(one, todo))


# ------------------------------------------------------------------ report
def report():
    from scipy.stats import binomtest
    L = {(y["tid"], y["lemma"]): y for y in jl(LEM)}
    print(f"{len(L)} evaluation lemmas audited (open {sum(1 for y in L.values() if y['status'] == 'open')}, held-out "
          f"{sum(1 for y in L.values() if y['heldout'])})")
    Fc = {k for k, y in L.items() if any(y["port_cond"])}; Fv = {k for k, y in L.items() if any(y["port_comp"])}
    op = {k for k, y in L.items() if y["status"] == "open"}; he = {k for k, y in L.items() if y["heldout"]}
    print(f"portfolio floor: conditional {len(Fc & op)} open + {len(Fc & he)} held-out; composable {len(Fv & op)} open + {len(Fv & he)} held-out")
    print("  per tactic (conditional / composable): " + ", ".join(f"{t}: {sum(y['port_cond'][i] for y in L.values())}/{sum(y['port_comp'][i] for y in L.values())}" for i, t in enumerate(PORT)))
    byk = {k: {r["key"]: r for r in y["proofs"]} for k, y in L.items()}
    succ = lambda a, k: a in L[k]["arms"] and L[k]["arms"][a]["c"] > 0
    comp = lambda a, k: succ(a, k) and any(byk[k][q]["comp_ok"] for q in L[k]["arms"][a]["keys"] if q in byk[k])
    print("\narm   | CONDITIONAL open / held-out | COMPOSABLE open / held-out | successes: search-only, not composable (names unproved | search term "
          "names unproved | other) | beyond floor: cond open/held, comp open/held")
    res = {}
    for a in ARMS:
        ks = [k for k in L if a in L[k]["arms"]]
        so = [k for k in ks if succ(a, k)]; co = [k for k in ks if comp(a, k)]
        # search-dependent: every stored proof has a search call that RAN (gave a suggestion); `simp <;> exact?` whose simp closes the goal
        # never runs exact? (0 suggestions) and counts as search-free
        sonly = sum(1 for k in so if all(byk[k][q]["search"] and byk[k][q].get("search_ran", True) for q in L[k]["arms"][a]["keys"] if q in byk[k]))
        nc = [k for k in so if k not in co]; why = collections.Counter()
        for k in nc:
            fl = [byk[k][q] for q in L[k]["arms"][a]["keys"] if q in byk[k]]
            why["names" if any(r["names_unproved"] for r in fl) else "search" if any(r.get("subst_unproved") for r in fl) else "other"] += 1
        res[a] = dict(so=set(so), co=set(co))
        print(f"{a:5s} | {len(set(so) & op):3d} / {len(set(so) & he):3d} | {len(set(co) & op):3d} / {len(set(co) & he):3d} | {sonly:3d}, {len(nc):3d} "
              f"({why['names']} | {why['search']} | {why['other']}) | {len((set(so) & op) - Fc):3d}/{len((set(so) & he) - Fc):3d}, "
              f"{len((set(co) & op) - Fv):3d}/{len((set(co) & he) - Fv):3d}")
    # trained vs base: held-out per-try rate (conditional by construction) over all held-out lemmas and over those beyond the floor
    r_ = lambda a, k: L[k]["arms"][a]["c"] / L[k]["arms"][a]["n"]
    print("\nheld-out per-try rate (pooled rows; E0's conditional check) and sign test vs base, all held-out | held-out beyond the conditional floor")
    for a in ARMS:
        out = []
        for sel in (he, he - Fc):
            ks = [k for k in sel if a in L[k]["arms"] and "base" in L[k]["arms"]]
            up = sum(1 for k in ks if r_(a, k) > r_("base", k)); dn = sum(1 for k in ks if r_(a, k) < r_("base", k))
            pr = sum(r_(a, k) for k in ks) / max(1, len(ks)); pb = sum(r_("base", k) for k in ks) / max(1, len(ks))
            out.append(f"n={len(ks)} rate {pr:.3f} (base {pb:.3f}) up:down {up}:{dn} p={binomtest(up, up + dn).pvalue if up + dn else 1.0:.2g}")
        print(f"{a:5s} " + " | ".join(out))
    print("\nopen lemmas reached only by the arm : only by base (conditional | composable; all | beyond the floor)")
    for a in ARMS[1:]:
        s = []
        for X, Fl in (("so", Fc), ("co", Fv)):
            A_, B_ = res[a][X] & op, res["base"][X] & op
            s.append(f"{len(A_ - B_)}:{len(B_ - A_)} | {len((A_ - B_) - Fl)}:{len((B_ - A_) - Fl)}")
        print(f"{a:5s} cond {s[0]}   comp {s[1]}")
    tr = set().union(*(res[a]["so"] for a in ARMS[1:])) & op; trc = set().union(*(res[a]["co"] for a in ARMS[1:])) & op
    print(f"\nopen lemmas reached by some trained arm: conditional {len(tr)} (beyond floor {len(tr - Fc)}), composable {len(trc)} (beyond floor {len(trc - Fv)}); "
          f"base {len(res['base']['so'] & op)} / {len(res['base']['co'] & op)}")


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
