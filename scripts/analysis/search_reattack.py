"""(b) of the search-tactic fix (1 Jan 2027; GPU + Lean only, no frontier calls; ledger #50).
A loop-board piece whose exact?/apply? proof does not hold in the assembled file (t1 dualHook_mul_exp_le_p2_step6, t5
map_transposedChain_le_gridLevelForms_p1_step5: the search closed the goal with an UNPROVED earlier step of the plan, ledger #49/#50) is
re-attacked with the trained mixture as in the finish move (base model + the theorem's E0 adapters: GRPO both folds, PKPO both folds; no
self-distilled adapter exists for t1/t5), 256 samples in rounds of 64, prompted with the verified pieces only (no unproved step as a fact).
A candidate that passes the piece check counts only if the theorem's solve file (fps try_solve: file prefix + the dependency closure with
proofs + the theorem) compiles with it; then the strict audit, and the kernel re-check (kernel_recheck.py) follows separately.
    LEAN_REMOTE=... python3 scripts/analysis/search_reattack.py 1:dualHook_mul_exp_le_p2_step6 5:map_transposedChain_le_gridLevelForms_p1_step5
    ... search_reattack.py fin:14:NAME ...   (a finished FIN board of the finish move: the theorem's adapters from trip_prover.json, incl.
    the self-distilled one, on its home host)
  -> runs/bp/search_reattack.jsonl, runs/bp/search_reattack_solves.jsonl (rows with solved/src for kernel_recheck.py)"""
import concurrent.futures as cf, importlib.util, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_argv = list(sys.argv); sys.argv = ["x", "report"]
import e1 as E1
F, B, T = E1.F, E1.B, E1.T
sys.argv = ["e2.py", "fin", "srch", "--prover", os.path.join(B.ROOT, "runs/bp/e2/trip_prover.json")]
_sp = importlib.util.spec_from_file_location("e2", os.path.join(HERE, "e2.py")); E2 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(E2)
sys.argv = _argv
OUT = os.path.join(B.ROOT, "runs/bp/search_reattack.jsonl"); SOL = os.path.join(B.ROOT, "runs/bp/search_reattack_solves.jsonl")
HOST = "wsp6"
import re
SEARCH = re.compile(r"(?<![\w'.])(exact\?|apply\?)")
ADS = {1: dict(grpo=["C_t1_f0", "C_t1_f1"], pkpo=["D_t1_f0", "D_t1_f1"]), 5: dict(grpo=["C_t5_f0", "C_t5_f1"], pkpo=["D_t5_f0", "D_t5_f1"])}


class Shim:
    """what e2.attack_one reads of a theorem: arm, tid, x, tt['adapters']."""
    def __init__(self, tid, x, ad): self.arm, self.tid, self.x, self.tt = "srch", tid, x, dict(adapters=ad)


def vctx(th, RS, n):
    """ctx(n) with ONLY verified pieces as facts (fps.ctx keeps every earlier plan step, proved or not)."""
    lib, tp, t, r = F.tinfo(th.x); nd = th.tt["nodes"][n]; p = th.P(nd["plan"]); g = nd["step"]
    lst = th.tt["order"].get(g, []); pre = lst if n == g else lst[:lst.index(n)]
    facts = p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": facts = [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]] + facts
    keep = [m for m in facts + pre if m in RS and m != n]
    return tp + ("\n\n" + "\n\n".join(th.stmt(m) + " := by\n  sorry" for m in keep) if keep else ""), keep


def who(th, RS, m, fam="loop"):
    src = RS[m][0]
    return f"{fam} prover (7B)" if src == "prover" else f"{fam} frontier proof" if src == "opus" else f"{fam} frontier assembly from lemmas"


def board(fam, tid):
    if fam == "loop": return E1.board(tid)
    D0 = F.D; F.D = os.path.join(B.ROOT, "runs/bp/e2/fin")
    try: return F.Theorem("FIN", E1.ITEMS[tid])
    finally: F.D = D0


def adapters(fam, tid):
    """-> (host, {family: [(name, path)]})"""
    if fam == "loop": return HOST, {f: [(nm, f"/scratch/bp/e0/rlrun/{nm}/final") for nm in names] for f, names in ADS[tid].items()}
    spec = E2.PROVER["adapters"][str(tid)]
    return E2.PROVER["homes"][str(tid)], {f: [(nm, f"/scratch/bp/{p_}") for nm, p_ in spec[f]] for f in ("sft", "grpo", "pkpo") if spec.get(f)}


def piece_ok(th, RS, n, p):
    """the piece's assembled file: file prefix + its dependency closure (proofs, dependencies first) + the piece -> (ok, why)."""
    lib, tp, t, r = F.tinfo(th.x); deps = [m for m in th.all_nodes() if m != n and F.uses(m, p)]
    if any(m not in RS for m in deps): return False, "uses an unproved piece: " + ", ".join(m for m in deps if m not in RS)
    head = tp + "\n\n"; src = head
    for m in th._closure(RS, deps): src += th.stmt(m) + " :=" + RS[m][1].rstrip() + "\n\n"
    src += th.stmt(n) + " :=" + p.rstrip() + "\n"
    rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
    sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
    ok = rc == 0 and not errs and not sor and not o.startswith("error:")
    return ok, ("" if ok else ("; ".join(e[:160] for _, e in errs[:2]) + (" [sorry]" if sor else "") or o[-160:]))


RULEC = os.path.join(B.ROOT, "runs/bp/search_rule_checks.jsonl")


def main():
    """loop boards (t1, t5; run 1 Jan 19:56-20:42): a pass counted only if the theorem's solve file compiled. From 21:00 (FIN t14, two
    failing pieces on one route): a pass counts if it compiles in the PIECE's assembled file; once every listed piece of a board has an
    accepted proof, the theorem's solve is tried with all of them (full compile, strict audit)."""
    E2.setup_servers(); boards = {}; specs = []
    for spec in _argv[1:]:
        parts = spec.split(":"); fam = parts[0] if len(parts) == 3 else "loop"; tid, n = int(parts[-2]), parts[-1]
        if (fam, tid) not in boards:
            th = board(fam, tid)
            th.srch.update({y["key"]: y["ok"] for y in E1.jl(RULEC) if y.get("family") == fam and y["tid"] == tid})
            boards[(fam, tid)] = th
        specs.append((fam, tid, n))
    for fam, tid in boards:                                  # the listed pieces' search proofs no longer count
        th = boards[(fam, tid)]
        for f_, t_, n in specs:
            if (f_, t_) == (fam, tid): th.PP[n] = [q for q in th.PP.get(n, []) if not SEARCH.search(B.S.strip_comments(q))]
    acc = {}
    for fam, tid, n in specs:
        th = boards[(fam, tid)]; RS = th.recheck_search(); host, ads = adapters(fam, tid)
        ad = {f: dict(keys=[k for nm, p_ in lst for k in E2.load_adapter(host, nm, p_)]) for f, lst in ads.items()}
        c, keep = vctx(th, RS, n); sh = Shim(tid, th.x, ad)
        rec = dict(family=fam, tid=tid, piece=n, facts=keep, families={f: len(a["keys"]) for f, a in ad.items()}, rounds=[], accepted=None, accept_rule="piece file")
        E2.log(f"SRCH {fam} t{tid} {n}: {len(keep)} verified facts in context; adapters {rec['families']}; theorem resolves without it: {F.THM in RS}")
        used = 0
        while used < 256 and not rec["accepted"]:
            r = E2.attack_one(sh, 0, n, th.stmt(n), c, 64, phase="srch"); used += r.get("n", 0)
            rr = dict(n=r.get("n"), npass=r.get("npass"), byok=r.get("byok"), by=r.get("by"), infra=r.get("infra"), tried=[])
            if r.get("infra"): rec["rounds"].append(rr); time.sleep(120); continue
            for p in r.get("proofs", []):
                ok, why = piece_ok(th, RS, n, p); rr["tried"].append(dict(proof=p, ok=ok, why=why[:300]))
                if ok: rec["accepted"] = p; rec["accepted_by"] = [f for f, k in (r.get("byok") or {}).items() if k]; break
            rec["rounds"].append(rr)
            E2.log(f"SRCH {fam} t{tid} {n[-30:]}: {used}/256 samples, check passes {r.get('npass')} {r.get('byok')}; accepted {bool(rec['accepted'])}")
        rec["samples"] = used
        if rec["accepted"]: th.PP[n] = [rec["accepted"]]; acc[(fam, tid, n)] = rec.get("accepted_by")
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        E2.log(f"SRCH {fam} t{tid} {n}: done, {used} samples, accepted {bool(rec['accepted'])}")
    for (fam, tid), th in boards.items():
        if not all((f_, t_, n) in acc for f_, t_, n in specs if (f_, t_) == (fam, tid)): continue
        y = th.try_solve(); res = dict(family=fam, tid=tid, solve_try=True, solved=bool(y.get("solved")), why=(y.get("why") or "")[:300])
        if y.get("solved"):
            why = th.audit(y); RSs = th.resolve(); res.update(audit_ok=not why, audit_why=why, via=y["via"])
            res["provenance"] = {m: (f"re-attack ({', '.join(acc[(fam, tid, m)] or [])})" if (fam, tid, m) in acc else who(th, RSs, m, fam)) for m in RSs if m != F.THM}
            with open(SOL, "a") as f: f.write(json.dumps(dict(tid=tid, family=fam, solved=True, audit_ok=not why, via=y["via"], src=y["src"], provenance=res["provenance"])) + "\n")
        with open(OUT, "a") as f: f.write(json.dumps(res) + "\n")
        E2.log(f"SRCH {fam} t{tid}: solve with the accepted pieces: {res['solved']} {res.get('audit_why') or res['why'][:120]}")


def direct():
    """step (3) for the pieces (b) did not settle: up to 2 fresh direct frontier calls per piece with prompt (B) (e2.direct_prompt: lists +
    file prefix + the board pieces the checker allows, marked PROVED / NOT PROVED + the lemma + its progress report), tag rt_fin. Checked
    by the finish move's item rule (fps.check_item, no new lemmas); counted if every piece it names is proved and it compiles in its
    assembled file. Then the theorem's solve with every accepted piece (from (b) or (3)), full compile + strict audit."""
    specs = [a for a in _argv[1:] if not a.startswith("--")]; boards = {}; acc = {}
    for spec in specs:
        fam, tid, n = spec.split(":"); tid = int(tid)
        if (fam, tid) not in boards:
            th = board(fam, tid); th.srch.update({y["key"]: y["ok"] for y in E1.jl(RULEC) if y.get("family") == fam and y["tid"] == tid}); boards[(fam, tid)] = th
        th = boards[(fam, tid)]; th.PP[n] = [q for q in th.PP.get(n, []) if not SEARCH.search(B.S.strip_comments(q))]
        for y in E1.jl(OUT):                                  # accepted by (b)
            if y.get("family") == fam and y.get("tid") == tid and y.get("piece") == n and y.get("accepted"): acc[(fam, tid, n)] = ("re-attack " + ",".join(y.get("accepted_by") or []), y["accepted"])
            if y.get("family") == fam and y.get("tid") == tid and y.get("piece") == n and y.get("step") == "direct (B)":      # accepted by an earlier (3)
                for c_ in y["calls"]:
                    if c_.get("ok") and (fam, tid, n) not in acc:
                        th.tt["asm"].setdefault(n, []).append(dict(proof=c_["proof"], deps=c_["deps"], kind="prove", by="srch_opus", round=44)); acc[(fam, tid, n)] = ("frontier direct (B)", None)
    for spec in specs:
        fam, tid, n = spec.split(":"); tid = int(tid); th = boards[(fam, tid)]
        if (fam, tid, n) in acc and acc[(fam, tid, n)][1] and acc[(fam, tid, n)][0].startswith("re-attack"): th.PP[n] = [acc[(fam, tid, n)][1]]
    for spec in specs:
        fam, tid, n = spec.split(":"); tid = int(tid); th = boards[(fam, tid)]
        if (fam, tid, n) in acc: continue
        RS = th.recheck_search(); rec = dict(family=fam, tid=tid, piece=n, step="direct (B)", calls=[])
        for k in (1, 2):
            o = E2.F.ocall("srch", tid, "search_direct", E2.direct_prompt(th, RS, n))
            os.makedirs(os.path.join(B.ROOT, "runs/bp/e2/srch/answers"), exist_ok=True)
            open(os.path.join(B.ROOT, f"runs/bp/e2/srch/answers/{fam}_{tid}_{T.short(n)}_{k}_B.txt"), "w").write(o)
            m = re.search(r"###\s*ITEM[^\n]*\n(.*?)(?=###|\Z)", o, re.S); cbs = re.findall(r"```lean4?\n(.*?)```", m.group(1) if m else o, re.S)
            c_ = dict(k=k, usd=round(sum(u["cost"] for u in (getattr(B._ouse, "all", None) or [])), 3))
            if not cbs: c_.update(ok=False, why="no lean block")
            else:
                kind, proof, lem, deps, err = E2.F.check_item(th, n, cbs[-1], f"{T.short(n)}_s{k}_")
                if err or lem: c_.update(ok=False, why=(err or "introduced new lemmas")[:300])
                else:
                    ok, why = piece_ok(th, RS, n, proof); c_.update(ok=ok, why=why[:300], deps=deps, proof=proof)
                    if ok:
                        th.tt["asm"].setdefault(n, []).append(dict(proof=proof, deps=deps, kind="prove", by="srch_opus", round=44)); acc[(fam, tid, n)] = ("frontier direct (B)", proof)
            rec["calls"].append(c_)
            E2.log(f"SRCH direct {fam} t{tid} {n[-30:]} call {k}: {'PROVED' if c_.get('ok') else 'failed: ' + c_.get('why', '')[:120]} (${c_['usd']})")
            if c_.get("ok"): break
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
    for (fam, tid), th in boards.items():
        if not all((f_, t_, n) in acc for f_, t_, n in [(s.split(":")[0], int(s.split(":")[1]), s.split(":")[2]) for s in specs] if (f_, t_) == (fam, tid)): continue
        y = th.try_solve(); res = dict(family=fam, tid=tid, solve_try="after direct", solved=bool(y.get("solved")), why=(y.get("why") or "")[:300])
        if y.get("solved"):
            why = th.audit(y); RSs = th.resolve(); res.update(audit_ok=not why, audit_why=why, via=y["via"])
            res["provenance"] = {m: (acc[(fam, tid, m)][0] if (fam, tid, m) in acc else who(th, RSs, m, fam)) for m in RSs if m != F.THM}
            with open(SOL, "a") as f: f.write(json.dumps(dict(tid=tid, family=fam, solved=True, audit_ok=not why, via=y["via"], src=y["src"], provenance=res["provenance"])) + "\n")
        with open(OUT, "a") as f: f.write(json.dumps(res) + "\n")
        E2.log(f"SRCH {fam} t{tid}: solve with the accepted pieces: {res['solved']} {res.get('audit_why') or res['why'][:120]}")


def gaps():
    """t14's real gaps (approved 1 Jan ~21:25): route r23's last lemma route20_4 is an instance of the open plan step p2_step3, and
    p2_step2_r1_2_r3_1_r4_1 an instance of its open sub-lemma r5_1. In the order given (r5_1, then p2_step3): the trained mixture (base,
    self-distilled, GRPO, PKPO), 256 samples with verified facts only, and in parallel 2 direct frontier calls with prompt (B) (tag rt_fin);
    a proof counts if every piece it names is proved and it compiles in its assembled file. A proved r5_1 is given to p2_step3 as a
    verified fact (context, prompt, check). p2_step3 still open: one split (B), then one more pass on each new lemma. The board is kept in
    memory (the saved FIN board is not written; a copy goes to runs/bp/e2/srch/t14_board.json); the search proofs of route20_4 and r4_1
    stay, so under the substitute-then-re-check rule they count once what they name is proved. Then the theorem's solve."""
    specs = [a for a in _argv[1:] if not a.startswith("--") and ":" in a]; fam, tid = specs[0].split(":")[0], int(specs[0].split(":")[1])
    names = [x.split(":")[2] for x in specs]; R = 45
    E2.setup_servers(); th = board(fam, tid); th.save = lambda: None
    th.srch.update({y["key"]: y["ok"] for y in E1.jl(RULEC) if y.get("family") == fam and y["tid"] == tid})
    host, ads = adapters(fam, tid); ad = {f: dict(keys=[k for nm, p_ in lst for k in E2.load_adapter(host, nm, p_)]) for f, lst in ads.items()}
    sh = Shim(tid, th.x, ad); extra = {}                    # piece -> extra verified facts given to it
    ctx0 = th.ctx; av0 = E2.avail
    def ctx(n, allowed=None):
        lib, c = ctx0(n, allowed)
        return lib, c + "".join("\n\n" + th.stmt(m) + " := by\n  sorry" for m in extra.get(n, []))
    th.ctx = ctx; E2.avail = lambda th_, n: av0(th_, n) + extra.get(n, [])
    supplier = {}
    def attempt(n, label):
        RS = th.recheck_search(); c, keep = vctx(th, RS, n)
        c += "".join("\n\n" + th.stmt(m) + " := by\n  sorry" for m in extra.get(n, []) if m in RS)
        rec = dict(family=fam, tid=tid, piece=n, step=label, facts=keep + [m for m in extra.get(n, []) if m in RS], prover=None, opus=[])
        def prover():
            used, rounds = 0, []
            while used < 256:
                r = E2.attack_one(sh, R, n, th.stmt(n), c, 64, phase="gap"); used += r.get("n", 0)
                if r.get("infra"): time.sleep(120); continue
                rounds.append(dict(n=r.get("n"), npass=r.get("npass"), byok=r.get("byok")))
                for p in r.get("proofs", []):
                    ok, why = piece_ok(th, RS, n, p)
                    if ok: return dict(samples=used, rounds=rounds, proof=p, by=[f for f, k in (r.get("byok") or {}).items() if k])
                    rounds[-1].setdefault("rejected", []).append(why[:200])
            return dict(samples=used, rounds=rounds, proof=None)
        def opus(k):
            af = os.path.join(B.ROOT, f"runs/bp/e2/srch/answers/gap_{tid}_{T.short(n)}_{label}_{k}_B.txt")
            if os.path.exists(af) and os.path.getsize(af): o = open(af).read()          # resume: reuse a saved answer
            else:
                o = E2.F.ocall("srch", tid, "gap_direct", E2.direct_prompt(th, RS, n))
                os.makedirs(os.path.dirname(af), exist_ok=True); open(af, "w").write(o)
            m = re.search(r"###\s*ITEM[^\n]*\n(.*?)(?=###|\Z)", o, re.S); cbs = re.findall(r"```lean4?\n(.*?)```", m.group(1) if m else o, re.S)
            if not cbs: return dict(k=k, ok=False, why="no lean block")
            kind, proof, lem, deps, err = E2.F.check_item(th, n, cbs[-1], f"{T.short(n)}_g{k}_")
            if err or lem: return dict(k=k, ok=False, why=(err or "introduced new lemmas")[:300])
            deps = [m_ for m_ in th.all_nodes() if m_ != n and F.uses(m_, proof)]; ok, why = piece_ok(th, RS, n, proof)
            return dict(k=k, ok=ok, why=why[:300], proof=proof, deps=deps)
        with cf.ThreadPoolExecutor(3) as ex:
            fp = ex.submit(prover); fo = [ex.submit(opus, k) for k in (1, 2)]
            rec["prover"] = fp.result(); rec["opus"] = [f.result() for f in fo]
        pv = rec["prover"].get("proof"); ov = [o for o in rec["opus"] if o.get("ok")]
        if pv: th.PP[n] = [pv] + th.PP.get(n, [])
        for o in ov: th.tt["asm"].setdefault(n, []).append(dict(proof=o["proof"], deps=o["deps"], kind="prove", by="gap_opus", round=R))
        rec["proved_by"] = "both" if pv and ov else "trained prover" if pv else "frontier" if ov else "none"
        if pv or ov: supplier[n] = ("trained prover (" + ",".join(rec["prover"].get("by") or []) + ")") if pv else "frontier direct (B)"
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        E2.log(f"GAP {fam} t{tid} {label} {n[-35:]}: prover {'1' if pv else '0'}/{rec['prover']['samples']} {rec['prover'].get('by') or ''}, frontier "
               f"{len(ov)}/2 -> {rec['proved_by']}" + "".join(f" | call {o['k']}: {o.get('why', '')[:90]}" for o in rec["opus"] if not o.get("ok")))
        return bool(pv or ov)
    n1, n2 = names; RESUME = "--resume" in _argv
    if RESUME:                                              # (22:15) the split reused open trip sub-lemmas of p2_step3: one more pass on the
        bd = json.load(open(os.path.join(B.ROOT, "runs/bp/e2/srch/t14_board.json")))    # recomputed open leaves of the route, as the
        th.tt = bd["tt"]; th.PP = __import__("collections").defaultdict(list, bd["PP"]); supplier.update(bd["supplier"])   # finish move does
        RS = th.recheck_search(); ok1 = n1 in RS; ok2 = n2 in RS
        if ok1: extra[n2] = [n1]
        for m in th.all_nodes():
            if th.tt["nodes"][m].get("parent") == n2 or m.startswith(n2 + "_"): extra[m] = extra.get(n2, [])
        route = _argv[_argv.index("--route") + 1]; lv = E2.leaves(th, RS, th.P(route))
        E2.log(f"GAP {fam} t{tid} pass2 on the open leaves of route {route}: {[m[-30:] for m in lv]}")
        with cf.ThreadPoolExecutor(len(lv) or 1) as ex: list(ex.map(lambda l: attempt(l, "pass2b"), lv))     # the leaves in parallel
    else:
        ok1 = attempt(n1, "pass")
        if ok1: extra[n2] = [n1]
        ok2 = attempt(n2, "pass")
    if not ok2 and not RESUME:                              # one split (B), then one more pass on each new lemma
        RS = th.recheck_search()
        o = E2.F.ocall("srch", tid, "gap_split", E2.direct_prompt(th, RS, n2, E2.SPLIT1.replace("{n}", n2).replace("{R}", str(R))))
        open(os.path.join(B.ROOT, f"runs/bp/e2/srch/answers/gap_{tid}_{T.short(n2)}_split_B.txt"), "w").write(o)
        m = re.search(r"###\s*ITEM[^\n]*\n(.*?)(?=###|\Z)", o, re.S); cbs = re.findall(r"```lean4?\n(.*?)```", m.group(1) if m else o, re.S)
        srec = dict(family=fam, tid=tid, piece=n2, step="split (B)", ok=False)
        if cbs:
            kind, proof, lem, deps, err = E2.F.check_item(th, n2, cbs[-1], f"{T.short(n2)}_r{R}_")
            srec.update(err=err[:300] if err else None)
            if not err:
                nd = th.tt["nodes"][n2]; g = nd["step"]; lst = th.tt["order"].setdefault(g, [])
                for l in lem:
                    th.tt["nodes"][l["name"]] = dict(stmt=l["stmt"], plan=nd["plan"], step=g, parent=n2, round=R, depth=nd["depth"] + 1)
                    lst.insert(len(lst) if n2 == g else lst.index(n2), l["name"]); extra[l["name"]] = extra.get(n2, [])
                deps = [m_ for m_ in th.all_nodes() if m_ != n2 and F.uses(m_, proof)]
                th.tt["asm"].setdefault(n2, []).append(dict(round=R, proof=proof, deps=deps, kind=kind, by="gap_opus_split"))
                srec.update(ok=True, new=[l["name"] for l in lem], deps=deps); supplier[n2] = "frontier split (B), assembled from " + ", ".join(l["name"][-12:] for l in lem)
        else: srec["err"] = "no lean block"
        with open(OUT, "a") as f: f.write(json.dumps(srec) + "\n")
        E2.log(f"GAP {fam} t{tid} split {n2[-35:]}: {srec.get('new') or srec.get('err')}")
        for l in srec.get("new") or []: attempt(l, "pass2")
    json.dump(dict(tt=th.tt, PP=dict(th.PP), supplier=supplier), open(os.path.join(B.ROOT, "runs/bp/e2/srch/t14_board.json"), "w"))
    RS = th.recheck_search(); res = dict(family=fam, tid=tid, solve_try="after gaps", resolves=F.THM in RS, supplier=supplier)
    if F.THM in RS:
        y = th.try_solve(); res.update(solved=bool(y.get("solved")), why=(y.get("why") or "")[:300])
        if y.get("solved"):
            why = th.audit(y); RSs = th.resolve(); res.update(audit_ok=not why, audit_why=why, via=y["via"])
            res["provenance"] = {m: supplier.get(m) or E2.who(th, m) for m in RSs if m != F.THM and re.search(r"(?:theorem|lemma)\s+" + re.escape(m) + r"(?![\w'])", y["src"])}
            with open(SOL, "a") as f: f.write(json.dumps(dict(tid=tid, family=fam, solved=True, audit_ok=not why, via=y["via"], src=y["src"], provenance=res["provenance"])) + "\n")
    with open(OUT, "a") as f: f.write(json.dumps(res) + "\n")
    E2.log(f"GAP {fam} t{tid}: resolves {res['resolves']}, solved {res.get('solved')} {res.get('audit_why') or res.get('why', '')[:150]}")


if __name__ == "__main__":
    gaps() if "--gaps" in _argv else direct() if "--direct" in _argv else main()
