"""Bridge test (PLAN, 2 Jan 2027; approved to write by the user via the review; NOTHING runs until the redesign primary is frozen and the
review has checked the primary totals and this freeze). GPU + Lean only, no frontier calls (no Opus tag). Output runs/bp/bridge/.
Motivation (review): the DEV helper calls (t2, t10, t12, t29, t43) produced helpers that check but applications that do not close the gap.
Does a frontier-written helper, made available by name, let the small prover close the gap (test 1), or can the prover prove a helper
whose own proof failed but which closes the gap conditionally (test 2)?
INPUTS (mode screen, Lean only, from the redesign logs after all its phases; fixed before any draw):
  (i)  helpers (helpers.jsonl, every phase and root, both arms; apprentice-only rows included) that check ALONE in the verified context
       (true prefix + the board's rule-verified pieces with their real proofs + H; standard axioms), that are not the gap itself (rejected
       if `exact H` or `intros; exact H` closes the gap, or the statements match up to the name), and that are RELEVANT: `apply H` (or
       `intros; apply H`, or `refine H ?_ ...`) unifies with the gap's goal.
  (ii) helpers whose PROOF fails but whose application closes the gap conditionally (the root file compiles with H admitted and the
       answer's own target proof, else the connector, at the gap).
  Pooling (review): ONE eligible candidate per root per test, the first in the fixed order (redesign phase, call k, arm G before D,
  helper order in the answer); the others are recorded, never drawn on. Trivial passthroughs (H's proof is a premise applied to
  arguments, e.g. t10_G_1 dichotomy_of_zero_or_norm_eq := h a; or H's statement is a premise specialised: provable by applying one of its
  own hypotheses) stay eligible but are labelled and reported separately.
ARMS: base (untrained DeepSeek-Prover-V2-7B) and A_t (the root's self-distilled E0 adapter); t0, t21, t36 were E0's set-aside boards and
  have no A_t: base only there (stated in the report).
TEST 1 (inputs (i)): the gap's prompt (E0's prompt form, T.step_prompt, verified-only context) WITHOUT vs WITH H's statement shown as a
  proved lemma (`stmt := by sorry`, like every context fact; never a target proof); 64 draws per arm per condition, temperature 1,
  top_p 0.95, 6,000 tokens (E0's decoding). PRIMARY = availability: with vs without H, regardless of whether a proof uses H.
TEST 2 (inputs (ii)): the helper's statement itself as the target (same prompt form, the gap's verified-only context), 64 draws per arm; a
  proved helper then goes through the root assembly with the application that closed the gap conditionally. No credit for conditional
  files.
CHECKER (review, 2 Jan; and the user's rule for every new run: no candidate may see its siblings):
  every distinct candidate is checked ALONE in its own file: the full root assembly of redesign.py (true prefix, rule-verified pieces with
  REAL proofs, H with its REAL proof in test 1, the candidate at the gap, the pieces the gap unlocks, the unchanged theorem); no sorry
  anywhere in the checker context; exact?/apply? in a candidate replaced by Lean's term found in that single-candidate file, then the
  whole root re-assembled and re-checked; success = clean file, standard axioms, strict audit, kernel re-check. Verdicts cached per
  (root, condition, candidate text), never across different files' contents.
  Every success is kept, with: does its text use H; does the same proof still solve the root with H removed.
POSITIVE CONTROL (zero cost, before any draw): t6's gap route9_1 (open in 9 arms x 256 draws) with H = portable_bridge (the review's
  blind-session helper): the candidate `apply portable_bridge <;> rfl` must score as a with-H success and fail without H; test 2's path: H
  with its known proof + that application must solve the root.
REPORT: per gap and arm: successes / 64 with and without H, root solved with vs without; exact sign test over gaps (per arm) on the
  discordant pairs; passthrough-labelled inputs apart; test 2 per gap and arm.
    LEAN_REMOTE=rhbuild.minic python3 scripts/analysis/bridge.py screen | freeze | control | run test1|test2 | report"""
import collections, concurrent.futures as cf, hashlib, json, math, os, random, re, sys, threading, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_a = sys.argv; sys.argv = ["redesign.py"]; import redesign as R; sys.argv = _a
F, B, T = R.F, R.B, R.T
OUT = os.path.join(B.ROOT, "runs/bp/bridge"); os.makedirs(OUT, exist_ok=True)
RD = R.OUT
PHASES = ["pilot", "dev1", "conf1", "dev2", "conf2", "calexp"]
N, TEMP, TOP_P, MAXTOK = 64, 1.0, 0.95, 6000
NO_A = {0, 21, 36}                                   # E0 set-aside boards: no self-distilled adapter
SRV = os.path.join(OUT, "servers.json")              # frozen copy of runs/bp/rt/E0/top1_servers.json (base URLs; adapter -> URLs)
sha = R.sha; jl = R.jl; lock = threading.Lock()
def W(name, rec):
    with lock, open(os.path.join(OUT, name), "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def roots(): return {r["tid"]: r for r in json.load(open(os.path.join(RD, "roots.json")))}


def vpieces(tid):
    """the verified context with REAL proofs: true prefix + every rule-verified piece (dependency order), as in redesign.assemble."""
    th, rs, opts = R.board(tid); head, tk = R.true_prefix(tid)
    order = th._closure(rs, [n for n in th.all_nodes() if n in rs])
    return head, head + "".join(th.stmt(n) + " := " + rs[n][1].strip() + "\n\n" for n in order)


def vctx_prompt(tid, gap):
    """E0's prompt context for the gap with only verified facts (e0_audit.vctx: tp + verified earlier facts, statements only)."""
    th, rs, opts = R.board(tid); lib, tp, t, r = F.tinfo(th.x); nd = th.tt["nodes"][gap]; p = th.P(nd["plan"]); g = nd["step"]
    lst = th.tt["order"].get(g, []); pre = lst if gap == g else lst[:lst.index(gap)]
    facts = p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": facts = [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]] + facts
    keep = [m for m in dict.fromkeys(facts + pre) if m in rs and m != gap]
    return lib, tp + ("\n\n" + "\n\n".join(th.stmt(m) + " := by\n  sorry" for m in keep) if keep else "")


# ---------------------------------------------------------------- screening (Lean only; every check in its own file)
def hfull(h): return h["statement"].rstrip() + " :=" + (" " if not h["proof"].startswith((" ", "\n")) else "") + h["proof"].rstrip()


def check_alone(tid, h):
    """H alone after the verified context (real proofs): clean, no sorry, standard axioms."""
    head, ctx = vpieces(tid); src = ctx + hfull(h) + "\n\n#print axioms " + h["name"] + "\n"; a = ctx.count("\n") + 1
    rc, out = R.lean(src); ms = R.messages(out)
    errs = [t for l, c, s, t in ms if s == "error" and l >= a]; sor = [l for l, c, s, t in ms if SORRY_W((l, c, s, t)) and l >= a]
    ax = axioms_of(out, h["name"])
    return dict(ok=rc == 0 and not errs and not sor and not R.killed(rc, out) and ax is not None and ax <= R.STD, rc=rc,
                first_error=(errs[0][:300] if errs else ""), axioms=sorted(ax) if ax is not None else None, killed=R.killed(rc, out))


SORRY_W = lambda m: m[2] == "warning" and "declaration uses 'sorry'" in m[3].replace("`", "'")     # the predicate of R.verdict


def axioms_of(out, name):
    """H's own `#print axioms` line, by name, in either form (as R.verdict): the set of axioms, or None if the line is missing."""
    for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out):
        if n_ == name or n_.endswith("." + name): return {x.strip() for x in (a_ or "").split(",") if x.strip()}
    return None


def tactic_test(tid, gap, h, tactic, with_proof=True):
    """does `tactic` at the gap (after the verified context and H) elaborate without error? (screening only)"""
    th, rs, opts = R.board(tid); head, ctx = vpieces(tid)
    hs = hfull(h) if with_proof else h["statement"].rstrip() + " := by\n  sorry"
    src = ctx + hs + "\n\n" + th.stmt(gap) + " := by\n" + tactic + "\n"; a = src.count("\n") - tactic.count("\n") - 1
    rc, out = R.lean(src); errs = [t for l, c, s, t in R.messages(out) if s == "error" and l >= a]
    return dict(ok=not errs and not R.killed(rc, out), killed=R.killed(rc, out), first_error=(errs[0][:200] if errs else ""))


TRIVIAL = "  first\n  | exact {H}\n  | (intros; exact {H})\n  | fail \"NOT_TRIVIAL\""
RELEVANT = ("  first\n  | (apply {H}; all_goals sorry)\n  | (intros; apply {H}; all_goals sorry)\n" +
            "".join(f"  | (refine {{H}}{' ?_' * k}; all_goals sorry)\n" for k in range(1, 7)) + "  | fail \"IRRELEVANT\"")


def passthrough(tid, h):
    """label (review): H's proof is a premise applied to arguments, or H's statement follows by applying one of its own hypotheses."""
    sd = B.split_decl(hfull(h)); binders = set(re.findall(r"[\(\{\[⦃]\s*([^:\(\)\{\}\[\]]+?)\s*:", sd[1] if sd else h["statement"]))
    names = {n for b in binders for n in b.split()}
    body = re.sub(r"^\s*by\s*", "", B.S.strip_comments(h["proof"])).strip(); body = re.sub(r"^exact\s+", "", body)
    head_ = re.match(r"^\(?\s*(?:fun\s+[^=]*=>\s*|fun\s+[^↦]*↦\s*)?([\w'.₀-₉]+)", body)
    textual = bool(head_ and head_.group(1) in names and "\n" not in body.strip())
    th, rs, opts = R.board(tid); head, ctx = vpieces(tid)
    alt = re.sub(r"((?:theorem|lemma)\s+)" + re.escape(h["name"]) + r"(?![\w'.])", r"\g<1>" + h["name"] + "_pt_check", h["statement"], count=1)
    src = ctx + alt.rstrip() + " := by\n  intros\n  first\n  | assumption\n  | (apply_assumption <;> assumption)\n  | fail \"NOT_PASSTHROUGH\"\n"
    rc, out = R.lean(src); a = ctx.count("\n") + 1
    lean_pt = not [1 for l, c, s, t in R.messages(out) if s == "error" and l >= a] and not R.killed(rc, out)
    return dict(textual=textual, lean=lean_pt, label=textual or lean_pt, killed=R.killed(rc, out))


def conditional(tid, gap, routes, h, answer_file):
    """(ii): the root assembly with H admitted and the answer's own target proof (else the connector) at the gap."""
    blocks, info = R.parse_answer(open(os.path.join(RD, answer_file)).read(), gap)
    tgt = next((t for k, n, t in blocks if k == "target"), None) if blocks else None
    adm = ("helper", h["name"], h["statement"].rstrip() + " := by\n  sorry")
    tries = ([("answer", tgt)] if tgt else []) + [("connector", " by\n  first\n  | exact {0}\n  | (apply {0} <;> (first | rfl | assumption))\n  | fail \"CONNECTOR_MISS\"".format(h["name"]))]
    killed_any = False; diag = []
    for how, proof in tries:
        for pid in routes:
            src, meta = R.assemble(tid, gap, pid, [adm, ("target", gap, proof)]); rc, out = R.lean(src); v = R.verdict(src, meta, rc, out)
            killed_any = killed_any or v["killed"]
            hb = next(g for g in meta["ranges"] if g["kind"] == "helper")
            others = [m[0] for m in R.messages(out) if SORRY_W(m) and not hb["a"] <= m[0] <= hb["b"]]
            # DIAGNOSTIC eligibility only (final scoring stays fully strict): the strict audit may flag exactly the banned token after the
            # prefix, and the only banned token after the prefix must be the one placeholder `sorry` inside H's block
            tail_lines = src[len(meta["head"]):].split("\n"); off = meta["head"].count("\n")
            bans = [off + i + 1 for i, l in enumerate(tail_lines) if R.B.S.BANNED.search(R.B.S.strip_comments(l))]
            only_placeholder = len(bans) == 1 and hb["a"] <= bans[0] <= hb["b"] and "sorry" in tail_lines[bans[0] - off - 1]
            if (v["errors_before"] == v["errors_gap"] == v["errors_after"] == 0 and not v["killed"] and not others and
                    v["strict"] == ["banned token after the prefix"] and only_placeholder):
                return dict(ok=True, how=how, route=pid, application=proof)
            diag.append(dict(how=how, route=pid, bans=bans, others=others, strict=v["strict"], errors=[v["errors_before"], v["errors_gap"], v["errors_after"]],
                             killed=v["killed"], helper_lines=[hb["a"], hb["b"]], first_error=v["first_error"][:200]))
    return dict(ok=False, killed=killed_any, diag=diag)


def screen():
    S = json.load(open(os.path.join(RD, "spec.json"))); RO = roots()
    calls = {(c["tid"], c["arm"], c["k"]): c for c in jl(os.path.join(RD, "calls.jsonl")) if c.get("answer_file")}
    H = [h for h in jl(os.path.join(RD, "helpers.jsonl")) if h.get("kind", "helper") != "board_piece"]
    cands = []
    for h in H:
        t, arm, k = int(h["tid"]), h["arm"], int(h.get("k") or re.search(r"_(\d+)$", h["tag"]).group(1))
        c = calls.get((t, arm, k))
        if not c: continue
        blocks, _ = R.parse_answer(open(os.path.join(RD, c["answer_file"])).read(), RO[t]["gap"])
        allh = [n for kk, n, _ in (blocks or []) if kk == "helper"] or [x[0] for x in (R.parse_answer(open(os.path.join(RD, c["answer_file"])).read(), RO[t]["gap"])[1].get("orphan_helpers") or [])]
        cands.append(dict(h, tid=t, k=k, phase=c["phase"], answer_file=c["answer_file"], answer_sha256=sha(open(os.path.join(RD, c["answer_file"])).read()),
                          order=(PHASES.index(c["phase"]), k, 0 if arm == "G" else 1, allh.index(h["name"]) if h["name"] in allh else 99),
                          text_sha256=sha(hfull(h)), gap=RO[t]["gap"], routes=RO[t]["routes"]))
    cands.sort(key=lambda x: (x["tid"], x["order"]))
    def one(x):
      try:
        t, gap = x["tid"], x["gap"]; th, rs, opts = R.board(t)
        x["alone"] = check_alone(t, x)
        same = F.nz(re.sub(r"(?:theorem|lemma)\s+\S+", "", x["statement"], count=1)) == F.nz(re.sub(r"(?:theorem|lemma)\s+\S+", "", th.stmt(gap), count=1))
        x["trivial"] = dict(same_statement=same, **tactic_test(t, gap, x, TRIVIAL.replace("{H}", x["name"]), with_proof=False))
        x["relevant"] = tactic_test(t, gap, x, RELEVANT.replace("{H}", x["name"]), with_proof=False)
        x["passthrough"] = passthrough(t, x)
        x["conditional"] = conditional(t, gap, x["routes"], x, x["answer_file"]) if not x["alone"]["ok"] else None
        x["eligible_i"] = x["alone"]["ok"] and not x["trivial"]["ok"] and not same and x["relevant"]["ok"]
        x["eligible_ii"] = (not x["alone"]["ok"]) and bool(x["conditional"] and x["conditional"]["ok"]) and not x["trivial"]["ok"] and not same
        x["killed_checks"] = [k for k in ("alone", "trivial", "relevant", "passthrough", "conditional") if (x.get(k) or {}).get("killed")]
        x["undetermined"] = bool(x["killed_checks"])            # a timeout/kill decided nothing: logged and counted, never a silent drop
        return x
      except Exception as e:
        return dict(x, error=repr(e)[:300], eligible_i=False, eligible_ii=False, undetermined=True, killed_checks=["exception"])
    with cf.ThreadPoolExecutor(8) as ex: cands = list(ex.map(one, cands))
    open(os.path.join(OUT, "candidates.jsonl"), "w").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in cands))
    inputs = {"test1": {}, "test2": {}}
    for x in cands:
        for test, key in (("test1", "eligible_i"), ("test2", "eligible_ii")):
            if x[key] and str(x["tid"]) not in inputs[test]: inputs[test][str(x["tid"])] = x
    json.dump(inputs, open(os.path.join(OUT, "inputs.json"), "w"), indent=1, ensure_ascii=False)
    rep_ = dict(screened=len(cands), eligible_i=sum(x["eligible_i"] for x in cands), eligible_ii=sum(x["eligible_ii"] for x in cands),
                alone_ok=sum(bool((x.get("alone") or {}).get("ok")) for x in cands), trivial=sum(bool((x.get("trivial") or {}).get("ok")) for x in cands),
                irrelevant=sum(not (x.get("relevant") or {}).get("ok", False) for x in cands),
                passthrough=sum(bool((x.get("passthrough") or {}).get("label")) for x in cands),
                undetermined_killed=[(x["tid"], x["name"], x["killed_checks"]) for x in cands if x.get("undetermined")],
                errors=[(x["tid"], x["name"], x["error"]) for x in cands if x.get("error")])
    json.dump(rep_, open(os.path.join(OUT, "screen_report.json"), "w"), indent=1, ensure_ascii=False); print(json.dumps(rep_)[:1500], flush=True)
    print(f"{len(cands)} helpers screened; test 1 inputs {sorted(int(t) for t in inputs['test1'])}, test 2 inputs {sorted(int(t) for t in inputs['test2'])}; "
          f"passthrough-labelled test-1 inputs {sorted(int(t) for t, x in inputs['test1'].items() if x['passthrough']['label'])}", flush=True)


# ---------------------------------------------------------------- prompts, spec
def prompts(inp):
    P = {}
    for t, x in inp["test1"].items():
        lib, c = vctx_prompt(int(t), x["gap"]); th, rs, opts = R.board(int(t)); st = th.stmt(x["gap"])
        P[f"t{t}_test1_without"] = T.step_prompt(lib, c, x["gap"], st)
        P[f"t{t}_test1_with"] = T.step_prompt(lib, c + "\n\n" + x["statement"].rstrip() + " := by\n  sorry", x["gap"], st)
    for t, x in inp["test2"].items():
        lib, c = vctx_prompt(int(t), x["gap"])
        P[f"t{t}_test2"] = T.step_prompt(lib, c, x["name"], x["statement"].rstrip())
    return P


def freeze():
    inp = json.load(open(os.path.join(OUT, "inputs.json"))); P = prompts(inp); os.makedirs(os.path.join(OUT, "prompts"), exist_ok=True)
    for k, v in P.items(): open(os.path.join(OUT, f"prompts/{k}.txt"), "w").write(v)
    srv = json.load(open(os.path.join(B.ROOT, "runs/bp/rt/E0/top1_servers.json"))); json.dump(srv, open(SRV, "w"), indent=1)
    arms = {t: (["base"] if int(t) in NO_A else ["base", "A"]) for t in set(inp["test1"]) | set(inp["test2"])}
    ROLE = {r["tid"]: r["role"] for r in json.load(open(os.path.join(RD, "roots.json")))}; RS = json.load(open(os.path.join(RD, "spec.json")))
    RV = {(v["tid"], v["arm"], v["k"]): v for f in ("verdicts.jsonl", "verdicts_rescored.jsonl") for v in jl(os.path.join(RD, f))}   # re-scored rows win
    RV = [v for v in RV.values() if v.get("original_rule_pass") is not False]; CANDS = list(jl(os.path.join(OUT, "candidates.jsonl")))
    S = dict(test="bridge test (GPU + Lean only, no frontier calls)", status="frozen before any draw", frozen_at=time.strftime("%Y-%m-%d %H:%M:%S"),
             inputs={test: {t: dict(name=x["name"], arm=x["arm"], k=x["k"], phase=x["phase"], gap=x["gap"], text_sha256=x["text_sha256"],
                                    answer_sha256=x["answer_sha256"], passthrough=x["passthrough"], application=(x.get("conditional") or {}).get("application"),
                                    role=ROLE[int(t)], redesign_split=("DEV" if int(t) in RS["dev"] else "CONFIRMATION" if int(t) in RS["confirmation"] else "-"),
                                    redesign_solved=sorted(f"{v['arm']}{v['k']}" for v in RV if v["tid"] == int(t) and v["solved"]),
                                    others=[dict(name=y["name"], arm=y["arm"], k=y["k"], phase=y["phase"], text_sha256=y["text_sha256"]) for y in
                                            CANDS if y["tid"] == int(t) and y.get(key) and y["text_sha256"] != x["text_sha256"]])
                            for t, x in d.items()} for test, d, key in ((tt, inp[tt], kk) for tt, kk in (("test1", "eligible_i"), ("test2", "eligible_ii")))},
             candidates_sha256=sha(open(os.path.join(OUT, "candidates.jsonl")).read()), prompts={k: sha(v) for k, v in P.items()},
             arms=arms, no_adapter=sorted(NO_A), draws_per_arm_per_condition=N, decoding=dict(temperature=TEMP, top_p=TOP_P, max_tokens=MAXTOK),
             checker="each distinct candidate alone in its own file: redesign.py's full root assembly under the project's Lean options (real proofs for "
                     "every verified piece and for H; no sorry in the context); exact?/apply? substituted from that file, then re-assembled; clean, "
                     "standard axioms, strict audit, kernel re-check; every success logged with uses-H and solves-without-H",
             primary="test 1 availability: per arm, root solved (any of 64) with vs without H, exact sign test over the NOVEL roots' gaps whose input "
                     "is not a trivial passthrough; passthrough inputs, t6 (calibration) and t11/t31/t47 (exploratory) reported apart; test 2 reported "
                     "per root (no credit for conditional files)",
             pool="one candidate per root per test: the first in the fixed order (phase, call k, arm G then D, helper order in the answer); the "
                  "others are recorded under 'others' and not drawn",
             files={k: sha(open(v).read()) for k, v in [("bridge.py", __file__), ("redesign.py", R.__file__), ("servers.json", SRV)]})
    json.dump(S, open(os.path.join(OUT, "spec.json"), "w"), indent=1, ensure_ascii=False); print("spec.json written", flush=True)


# ---------------------------------------------------------------- scoring one candidate (alone), draws, control
def score_alone(tid, gap, routes, proof, h=None, application=None, test="test1"):
    """test1: the candidate at the gap (with H's real proof before it if h); test2: the candidate as H's proof + the frozen application."""
    th, rs, opts = R.board(tid)
    if test == "test1":
        text = "```lean4\n" + (hfull(h) + "\n\n" if h else "") + th.stmt(gap) + " :=" + proof.rstrip() + "\n```"
    else:
        text = "```lean4\n" + h["statement"].rstrip() + " :=" + proof.rstrip() + "\n\n" + th.stmt(gap) + " :=" + application.rstrip() + "\n```"
    v, _ = R.score(tid, gap, routes, "bridge", text, tag=test)
    return v


def control():
    """zero cost, before screening and before any draw: every function that decides an input or a success is tested on known cases."""
    bl = os.path.join(R.REV, "transition-pilot/bridge6/blind/runs/t6-1-register-name.lean"); dec = {T.short(n): d for n, d in F.decls_of(open(bl).read())}
    d = dec["portable_bridge"]; h = dict(name="portable_bridge", statement=(d[0] + d[1]).rstrip(), proof=d[2])
    gap = "neg_mem_flipSpace_Gamma_iff_route9_1"; cand = " by\n  apply portable_bridge <;> rfl"; th, rs, opts = R.board(6)
    res = {}
    res["test1_with_H_solved"] = score_alone(6, gap, ["r9"], cand, h=h)["solved"]                     # must be True
    res["test1_without_H_solved"] = score_alone(6, gap, ["r9"], cand, h=None)["solved"]               # must be False
    res["test2_path_solved"] = score_alone(6, gap, ["r9"], h["proof"], h=h, application=cand, test="test2")["solved"]   # True
    af = os.path.join(OUT, "control_answer.txt")
    open(af, "w").write("```lean4\n" + th.stmt(gap) + " :=" + cand + "\n```\n")
    cpb = conditional(6, gap, ["r9"], h, af); res["conditional_portable_bridge"] = cpb["ok"]          # True
    res["conditional_portable_bridge_detail"] = cpb
    irr = dict(name="rd_irrelevant_h", statement="theorem rd_irrelevant_h : (1 : ℕ) = 1", proof=" rfl")
    res["conditional_irrelevant"] = conditional(6, gap, ["r9"], irr, af)["ok"]                         # False
    res["alone_portable_bridge"] = check_alone(6, h)["ok"]                                             # True
    res["alone_axiom_free"] = check_alone(6, dict(name="rd_axfree_h", statement="theorem rd_axfree_h : True", proof=" trivial"))["ok"]   # True
    res["alone_broken"] = check_alone(6, dict(name="rd_broken_h", statement="theorem rd_broken_h : (1 : ℕ) = 2", proof=" rfl"))["ok"]  # False
    res["relevant_portable_bridge"] = tactic_test(6, gap, h, RELEVANT.replace("{H}", h["name"]), with_proof=False)["ok"]   # True
    res["trivial_portable_bridge"] = tactic_test(6, gap, h, TRIVIAL.replace("{H}", h["name"]), with_proof=False)["ok"]     # False
    res["passthrough_premise"] = passthrough(6, dict(name="rd_pt_h", statement="theorem rd_pt_h (P : Prop) (hp : P) : P", proof=" hp"))["label"]  # True
    res["passthrough_portable_bridge"] = passthrough(6, h)["label"]                                   # False
    want = dict(test1_with_H_solved=True, test1_without_H_solved=False, test2_path_solved=True, conditional_portable_bridge=True,
                conditional_irrelevant=False, alone_portable_bridge=True, alone_axiom_free=True, alone_broken=False, relevant_portable_bridge=True,
                trivial_portable_bridge=False, passthrough_premise=True, passthrough_portable_bridge=False)
    res["failed"] = [k for k, v in want.items() if res[k] != v]; res["passed"] = not res["failed"]; res["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(res, open(os.path.join(OUT, "control.json"), "w"), indent=1); print("BRIDGE CONTROLS", res, flush=True); return res["passed"]


def sample(url, model, prompt, n):
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": prompt}], n=n, temperature=TEMP, top_p=TOP_P, max_tokens=MAXTOK)).encode()
    for a in range(10):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=3600))
            return [c["message"]["content"] or "" for c in r["choices"]], (r.get("usage") or {}).get("completion_tokens", 0)
        except Exception as e: err = e; time.sleep(30)
    raise RuntimeError(f"sampling failed: {err}")


def target_url(arm, tid):
    S = json.load(open(SRV))
    if arm == "base": return random.choice([tuple(x) for x in S["base"]])
    return random.choice(S["adapters"][f"A_t{tid}"]), f"A_t{tid}"


def run(test):
    S = json.load(open(os.path.join(OUT, "spec.json"))); assert S["status"] == "frozen before any draw"
    assert json.load(open(os.path.join(OUT, "control.json")))["passed"], "positive control has not passed"
    inp = json.load(open(os.path.join(OUT, "inputs.json")))[test]; RO = roots()
    conds = ["without", "with"] if test == "test1" else [""]
    done = {(y["tid"], y["arm"], y["cond"]) for y in jl(os.path.join(OUT, f"{test}.jsonl"))}
    jobs = [(int(t), arm, c) for t in inp for arm in S["arms"][t] for c in conds if (int(t), arm, c) not in done]
    cache = {}
    def one(job):
        t, arm, cond = job; x = inp[str(t)]; key = f"t{t}_{test}" + (f"_{cond}" if cond else "")
        pr = open(os.path.join(OUT, f"prompts/{key}.txt")).read(); assert sha(pr) == S["prompts"][key]
        url, model = target_url(arm, t); outs, gen = sample(url, model, pr, N)
        name = x["gap"] if test == "test1" else x["name"]
        cands = [B.extract(o, name) for o in outs]
        W("draws.jsonl", dict(test=test, tid=t, arm=arm, cond=cond, model=model, url=url, prompt_sha256=sha(pr), gen_tokens=gen, raw=outs,
                              extracted=cands, t=time.strftime("%H:%M:%S")))           # every draw persisted BEFORE any scoring
        mult = collections.Counter(c for c in cands if c)                                   # exact extracted text (indentation matters)
        res = {}
        for c in sorted(mult):
            ck = (t, test, cond, c)                                                             # cache key: the raw exact proof text
            if ck not in cache:
                h = x if (test == "test2" or cond == "with") else None
                v = score_alone(t, x["gap"], RO[t]["routes"], " " + c if not c.startswith((" ", "\n")) else c, h=h,
                                application=(x.get("conditional") or {}).get("application"), test=test)
                extra = {}
                if v["solved"] and test == "test1" and cond == "with":
                    extra = dict(uses_H=F.uses(x["name"], c), solves_without_H=score_alone(t, x["gap"], RO[t]["routes"], " " + c if not c.startswith((" ", "\n")) else c, h=None)["solved"])
                cache[ck] = dict(solved=v["solved"], gap_composable=v.get("gap_composable"), why=v.get("why"), **extra,
                                 runs=[{k: r.get(k) for k in ("route", "cls", "first_error", "killed", "kernel_ok", "search_total", "search_substituted_n")}
                                       for r in v.get("runs", [])], src=next((r.get("src") for r in v.get("runs", []) if r.get("src")), None))
                first = True
            else: first = False
            res[c] = cache[ck]
            W("cand_verdicts.jsonl", dict(test=test, tid=t, arm=arm, cond=cond, proof=c, mult=mult[c], cached=not first,
                                          **{k: v_ for k, v_ in cache[ck].items() if k != "src"}))   # every candidate of every job, failures too
        succ = [dict(proof=c, mult=mult[c], **{k: v for k, v in r.items() if k != "src"}, src=r.get("src")) for c, r in res.items() if r["solved"]]
        W(f"{test}.jsonl", dict(tid=t, arm=arm, cond=cond, input=x["name"], model=model, url=url, n=N, gen_tokens=gen, distinct=len(mult),
                                c=sum(mult[c] for c, r in res.items() if r["solved"]), composable=sum(mult[c] for c, r in res.items() if r.get("gap_composable")),
                                successes=succ, t=time.strftime("%H:%M:%S")))
        print(f"{test} t{t} {arm} {cond}: {sum(mult[c] for c, r in res.items() if r['solved'])}/{N} solved ({len(mult)} distinct)", flush=True)
    with cf.ThreadPoolExecutor(8) as ex: list(ex.map(one, jobs))
    report()


def signtest(b, c):
    n = b + c
    return 1.0 if not n else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def report():
    L = [f"bridge test, {time.strftime('%Y-%m-%d %H:%M')}"]
    Y = {(y["tid"], y["arm"], y["cond"]): y for y in jl(os.path.join(OUT, "test1.jsonl"))}
    S = json.load(open(os.path.join(OUT, "spec.json"))) if os.path.exists(os.path.join(OUT, "spec.json")) else {}
    for arm in ("base", "A"):
        b = c = 0; rows = []
        for t in sorted({k[0] for k in Y}):
            w, wo = Y.get((t, arm, "with")), Y.get((t, arm, "without"))
            if not (w and wo): continue
            inp_ = S.get("inputs", {}).get("test1", {}).get(str(t), {}); pt = inp_.get("passthrough", {}).get("label"); role = inp_.get("role", "novel")
            ws, wos = w["c"] > 0, wo["c"] > 0
            if role == "novel" and not pt: b += ws and not wos; c += wos and not ws
            rows.append(f"  t{t:2d} with {w['c']}/{w['n']} without {wo['c']}/{wo['n']}{'  [passthrough: not in the primary]' if pt else ''}"
                        f"{'  [' + role + ': not in the primary]' if role != 'novel' else ''}")
        L += [f"TEST 1 {arm} (primary: novel roots, no passthrough): with-only {b}, without-only {c}, exact sign test p = {signtest(b, c):.3f}"] + rows
    for y in jl(os.path.join(OUT, "test2.jsonl")): L.append(f"TEST 2 t{y['tid']} {y['arm']}: {y['c']}/{y['n']} root solved via the proved helper")
    txt = "\n".join(L) + "\n"; open(os.path.join(OUT, "summary.txt"), "w").write(txt); print(txt, flush=True)


if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "report"
    if m == "run": run(sys.argv[2])
    else: {"screen": screen, "freeze": freeze, "control": control, "report": report}[m]()
