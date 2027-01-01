"""E1 of the paper (docs/paper/main.tex, Sec. 'E1' and Appendix A): does the frontier model finish with what the prover verified?
Paired by theorem (the factorized loop's final boards on the 38; theorems the loop already solved are left out); each condition gets
2 Opus calls, the second with Lean's feedback:
  i    look-again on the board BEFORE training (the loop's final board);
  ii   look-again on the board AFTER E0 (the final board + every open lemma a trained prover verified in E0: --e0 FILE[,FILE]);
  iii  Opus alone (B.opus_task, 2 attempts, both lemma lists), same number of calls.
Look-again prompt: the theorem, its file prefix, both lemma lists, and the board (every plan; verified lemmas with proofs; open lemmas
with their 2 best failed attempts). Allowed outputs: a PROOF of the theorem (verified lemmas are in the checked file with their
proofs), a ROUTE (at most 4 new lemmas + the theorem from them and verified lemmas; new lemmas go to the base prover once, 64
samples each), or proofs of OPEN lemmas (a plan whose pieces are then all verified is assembled).
Path labels: (a) the board after E0 already completes a plan (no call needed); (b) PROOF using a verified lemma; (c) ROUTE whose new
lemmas the prover proved; (d) Opus's proof of an open lemma completes a plan; 'direct' = PROOF using no verified lemma.
Every solve: the whole file recompiled after the real file prefix, `#print axioms` standard only, no banned tokens, statement unchanged.
Usage: OPUS_TAG=rt_E1 LEAN_REMOTE=... python3 scripts/analysis/e1.py run [--conds i,ii,iii] [--tids ...] [--cap-usd 80] [--par 6]
       [--e0 runs/bp/rt/E0/attack.jsonl] [--prover base@8301]
       python3 scripts/analysis/e1.py report"""
import collections, concurrent.futures as cf, json, os, random, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = ["fps.py", "e1", "A", "--items", os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/adapt2/main/definitive38.json")]
import importlib.util
_spec = importlib.util.spec_from_file_location("fps", os.path.join(HERE, "fps.py")); F = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(F)
sys.argv = _argv
B, T = F.B, F.T
OUT = os.path.join(B.ROOT, "runs/bp/rt/E1"); os.makedirs(OUT, exist_ok=True)
LOOP = os.path.join(B.ROOT, "runs/bp/fps/A/loop")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
ITEMS = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}
CAP = B.arg("--cap-usd", 80.0); lock = threading.Lock(); STD = {"propext", "Classical.choice", "Quot.sound"}
# --uncut (1 Jan 2027): the first run cut the look-again prompt to lib[-8000:] + tp[-12000:] + board[-30000:], and the board lists the
# best plans first, so on 31 of 36 boards the best plans were dropped. --uncut shows all of it; results go to res_uncut.jsonl.
UNCUT = "--uncut" in sys.argv; RESF = os.path.join(OUT, "res_uncut.jsonl" if UNCUT else "res.jsonl")
uses = F.uses

LOOKAGAIN = """You are proving one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. A team (a planner and a small automated prover) has built a BOARD of partial proofs for it: PLANS, each a list of stepping-stone lemmas plus a proof of the theorem from them. Every lemma on the board is marked VERIFIED (Lean checked a complete proof, shown) or OPEN (no proof found yet; up to 2 failed attempts with Lean's errors are shown).

VERIFIED lemmas are available to you by name: in the checked file they come, with their proofs, right before the theorem. OPEN lemmas are NOT available.

Finish the theorem. Do one or more of:
(A) PROOF: a complete proof of the theorem. You may use verified lemmas, Mathlib, and the file's earlier statements.
(B) ROUTE: at most 4 NEW lemmas named `{thm}_la_1`, `{thm}_la_2`, ..., each followed by `:= by sorry`, then the theorem with its statement unchanged and a complete proof using them, verified lemmas and Mathlib. Each new lemma must be true, fully stated, and much easier than the theorem: the small prover (good at short proofs with `simp`, `rw`, `exact`, `apply`, `linarith`, `omega`, a named lemma) will attack them.
(C) LEMMA: complete proofs of OPEN lemmas (statements unchanged), so that some plan has all its lemmas verified.

Output format: sections `### PROOF`, `### ROUTE`, `### LEMMA <name>`, each followed by exactly one ```lean4 code block. Rules: no `sorry` except as the proofs of ROUTE lemmas; no `admit`, `native_decide` or new axioms; do not change any statement."""


def tag_spent():
    tag = os.environ.get("OPUS_TAG", ""); tot = 0.0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("tag") == tag: tot += r.get("cost", 0)
    return tot


class Capped(Exception): pass


def call(prompt, use):
    if tag_spent() >= CAP: raise Capped(f"cap ${CAP}")
    B._ouse.all = []; o = B.opus(prompt); use += list(B._ouse.all); return o or ""


# ---------------------------------------------------------------- board
def e0_proofs(files):
    """open-lemma proofs found by trained provers in E0 (attack records of trained arms, and RL in-loop rollouts)."""
    P = collections.defaultdict(list)
    for f in files:
        for y in jl(f):
            if y.get("arm") in (None, "base") or y.get("infra"): continue
            for p in y.get("proofs", [y.get("proof")] if y.get("proof") else []):
                key = (y["tid"], y["lemma"])
                if p and p not in P[key]: P[key].append(p)
    return P


def board(tid, extra=None):
    th = F.Theorem("loop", ITEMS[tid])
    if extra:
        for (t_, n), ps in extra.items():
            if t_ == tid and n in th.tt["nodes"]:
                for p in ps:
                    if p not in th.PP[n]: th.PP[n].append(p)
    return th


def verified_head(th, RS):
    """tp + every verified piece with its proof (pieces that fail to compile together are dropped). -> (head, kept names)."""
    lib, tp, t, r = F.tinfo(th.x); keep = [n for n in th.all_nodes() if n in RS]
    for it in range(5):
        head = tp + "\n\n"; line = head.count("\n") + 1; ranges = []
        for n in keep:
            blk = th.stmt(n) + " :=" + RS[n][1].rstrip() + "\n\n"; ranges.append((n, line, line + blk.count("\n") - 1)); head += blk; line += blk.count("\n")
        if not keep: return head, keep
        rc, o = B.lean(head)
        if o.startswith("error:"): time.sleep(60); continue
        errs = T.errors_after(o, tp.count("\n") + 3)
        sor = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o)]
        bad = {n for n, a, b in ranges if any(a <= l <= b for l, _ in errs) or any(a <= l <= b for l in sor)}
        if not bad: return head, keep
        drop = set(bad)
        for n in keep:
            if any(d in drop for d in RS[n][2]): drop.add(n)
        keep = [n for n in keep if n not in drop]
    return tp + "\n\n", []


def render(th, RS, kept):
    lib, tp, t, r = F.tinfo(th.x); s = []
    for p in th.ranked_plans(RS):
        nm = [m for st in p["steps"] for m in th.tt["order"].get(st, []) + [st]]
        s.append(f"-- ===== {'ROUTE' if p['kind'] == 'route' else 'PLAN'} {p['id']}: {sum(m in kept for m in nm)}/{len(nm)} lemmas verified")
        for m in nm:
            if m in kept: s.append(f"-- VERIFIED\n{th.stmt(m)} :={RS[m][1].rstrip()[:1500]}")
            else:
                fs = sorted([f for y in th.REC.get(m, []) for f in y.get("fails", [])], key=lambda f: (f[1].count("error"), -len(f[0])))[:2]
                s.append(f"-- OPEN\n{th.stmt(m)} := by sorry" + "".join(f"\n/- failed attempt:\n{p_[:600]}\nLean: {e[:300]}\n-/" for p_, e in fs))
        s.append(f"-- the theorem from plan {p['id']}'s lemmas:\n{t['stmt']} :={p['asm'].rstrip()[:1200]}")
    return "\n\n".join(s)


# ---------------------------------------------------------------- checks
def compile_thm(head, lem, t, proof):
    """head + new lemmas (sorry) + theorem. -> error text ('' = compiles)."""
    src = head + "".join(l["stmt"] + " := by\n  sorry\n\n" for l in lem); a0 = src.count("\n") + 1
    src += t["stmt"] + " :=" + proof.rstrip() + "\n"
    for k in range(3):
        rc, o = B.lean(src)
        if not o.startswith("error:"): break
        time.sleep(60)
    else: return "INFRA"
    errs = T.errors_after(o, head.count("\n") + 1)
    sor = any(int(m.group(1)) >= a0 for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o))
    if rc != 0 and not errs: return "INFRA lean exited without errors"
    if errs or sor: return "; ".join(e.split(": error", 1)[-1][:300] for _, e in errs[:4]) + (" the proof is incomplete (sorry)" if sor else "")
    return ""


def audit(th, src_body, thm_name):
    """the whole solution after the REAL file prefix; #print axioms of the theorem; banned tokens."""
    if B.S.BANNED.search(B.S.strip_comments(src_body)): return ["banned token"]
    return F.compile_check(F.real_head(th.x), src_body, [thm_name])


def prover_attack(lib, c, n, stmt, k=64):
    prompt = T.step_prompt(lib, c, n, stmt); outs = []
    for j in range(0, k, 16): outs += B.prover(PROVER, prompt, 16)
    cands = sorted({p.strip() for p in (B.extract(o, n) for o in outs) if p})
    if not cands: return None
    groups = [cands[g:g + 8] for g in range(0, len(cands), 8)]      # groups checked in parallel (same verdicts, less wall time)
    with cf.ThreadPoolExecutor(len(groups)) as ex: res = [r for rr in ex.map(lambda gr: B.check(dict(name=n, stmt=stmt), c, gr), groups) for r in rr]
    ok = [p for p, (g, _) in zip(cands, res) if g]
    return min(ok, key=len) if ok else None


# ---------------------------------------------------------------- conditions
def look_again(tid, cond, extra):
    th = board(tid, extra if cond == "ii" else None); lib, tp, t, r = F.tinfo(th.x); thm = T.short(t["name"])
    RS = th.resolve(); use = []; rec = dict(tid=tid, cond=cond, solved=False, path=None, calls=0)
    head, kept = verified_head(th, RS); rec.update(verified=len(kept), open=sum(1 for n in th.all_nodes() if n not in RS))
    if F.THM in RS:                                          # the E0 proofs complete a plan: path (a), no frontier call
        y = th.try_solve()
        if y.get("solved"):
            why = audit(th, y["src"], t["name"])
            rec.update(solved=not why, path="a", audit=why, src=y["src"]); return rec
    if UNCUT: prompt = LOOKAGAIN.replace("{thm}", thm) + "\n\n```lean4\n" + lib + tp + "\n\n" + render(th, RS, kept) + "\n```"
    else: prompt = LOOKAGAIN.replace("{thm}", thm) + "\n\n```lean4\n" + lib[-8000:] + tp[-12000:] + "\n\n" + render(th, RS, kept)[-30000:] + "\n```"
    rec["prompt_chars"] = len(prompt); hist = ""
    for k in range(2):
        try: o = call(prompt + hist, use)
        except Capped as e: rec["capped"] = str(e); break
        rec["calls"] += 1; secs = {}; fb = []; rec.setdefault("answers", []).append(o[-12000:])
        for m in re.finditer(r"###\s*(PROOF|ROUTE|LEMMA\s+(\S+))[^\n]*\n(.*?)(?=###\s*(?:PROOF|ROUTE|LEMMA)|\Z)", o, re.S):
            key = "LEMMA:" + m.group(2).strip("` ") if m.group(2) else m.group(1); secs[key] = m.group(3)
        blocks = {k_: (re.findall(r"```lean4?\n(.*?)```", v, re.S) or [None])[-1] for k_, v in secs.items()}
        if not blocks: fb.append("No `### PROOF`, `### ROUTE` or `### LEMMA <name>` section with a ```lean4 block was found.")
        # (A) proof
        if blocks.get("PROOF"):
            lem, proof = F.parse_block(blocks["PROOF"], t["name"], "@none@")
            if proof is None: fb.append("PROOF: no proof of the theorem in the block")
            elif B.S.BANNED.search(B.S.strip_comments(proof)): fb.append("PROOF: banned keyword")
            else:
                err = compile_thm(head, [], t, proof)
                if not err:
                    body = head[len(tp) + 1:] + t["stmt"] + " :=" + proof.rstrip() + "\n"; why = audit(th, body, t["name"])
                    used = [n for n in kept if uses(n, proof)]
                    rec.update(solved=not why, path=("b" if used else "direct"), used=used, audit=why, src=body, at_call=k + 1)
                    if not why: break
                else: fb.append(f"PROOF did not compile: {err[:1500]}")
        # (C) lemma proofs
        newly = []
        for key, blk in blocks.items():
            if not key.startswith("LEMMA:") or blk is None: continue
            n = next((m for m in th.all_nodes() if T.short(m) == T.short(key[6:])), None)
            if n is None or n in RS: fb.append(f"LEMMA {key[6:]}: not an open lemma of the board"); continue
            lem, proof = F.parse_block(blk, n, "@none@")
            if proof is None or B.S.BANNED.search(B.S.strip_comments(proof)): fb.append(f"LEMMA {n}: no usable proof"); continue
            _, c = th.ctx(n); l2, err = F.compile_new(c + "\n\n", [], th.stmt(n), proof)
            if err: fb.append(f"LEMMA {n} did not compile: {err[:800]}"); continue
            th.tt["asm"].setdefault(n, []).append(dict(round=99, proof=proof, deps=[m for m in th.all_nodes() if m != n and uses(m, proof) and m in RS], kind="prove"))
            newly.append(n)
        if newly:
            RS = th.resolve(); rec["lemmas_proved"] = rec.get("lemmas_proved", []) + newly
            if F.THM in RS:
                y = th.try_solve()
                if y.get("solved"):
                    why = audit(th, y["src"], t["name"]); rec.update(solved=not why, path="d", audit=why, src=y["src"], at_call=k + 1)
                    if not why: break
            head, kept = verified_head(th, RS)
        # (B) route
        if blocks.get("ROUTE"):
            lem, proof = F.parse_block(blocks["ROUTE"], t["name"], f"{thm}_la_")
            if proof is None: fb.append("ROUTE: no proof of the theorem in the block")
            elif B.S.BANNED.search(B.S.strip_comments(proof)): fb.append("ROUTE: banned keyword in the theorem's proof")
            else:
                err = compile_thm(head, lem, t, proof)
                if err: fb.append(f"ROUTE did not compile: {err[:1500]}")
                else:
                    c = head.rstrip() + "\n\n"; got = {}
                    for l in lem:
                        p = prover_attack(lib, c, l["name"], l["stmt"]); got[l["name"]] = p
                        c += l["stmt"] + (" :=" + p.rstrip() if p else " := by\n  sorry") + "\n\n"
                    rec.setdefault("routes", []).append(dict(n=len(lem), proved=sum(bool(v) for v in got.values())))
                    if all(got.values()):
                        body = c[len(tp) + 1:] + t["stmt"] + " :=" + proof.rstrip() + "\n"; why = audit(th, body, t["name"])
                        rec.update(solved=not why, path="c", audit=why, src=body, at_call=k + 1)
                        if not why: break
                    else: fb.append("ROUTE compiled, but the prover did not prove: " + ", ".join(n for n, v in got.items() if not v))
        rec.setdefault("feedback", []).append(fb)
        hist = "\n\nYour previous answer:\n" + o[-6000:] + "\n\nResult (Lean):\n" + "\n".join("- " + f for f in fb) + "\nTry again; same output format."
    rec.update(use=use, usd=round(sum(u["cost"] for u in use), 4), tot=sum(u["ctx"] + u["out"] for u in use))
    return rec


def alone(tid):
    th = board(tid); lib, tp, t, r = F.tinfo(th.x); use = []; rec = dict(tid=tid, cond="iii", solved=False, path=None, calls=0)
    prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + (lib + tp + "\n\n" + t["stmt"] + " := by\n  sorry")[-30000:] + "\n```"; hist = ""
    for k in range(2):
        try: o = call(prompt + hist, use)
        except Capped as e: rec["capped"] = str(e); break
        rec["calls"] += 1; p = B.extract(o, t["name"]); rec.setdefault("answers", []).append(o[-12000:])
        ok, err = B.check(t, tp, [p])[0]
        if ok:
            body = t["stmt"] + " :=" + p.rstrip() + "\n"; why = audit(th, body, t["name"])
            rec.update(solved=not why, path="direct", audit=why, src=body, at_call=k + 1)
            if not why: break
        hist += f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it."
    rec.update(use=use, usd=round(sum(u["cost"] for u in use), 4), tot=sum(u["ctx"] + u["out"] for u in use))
    return rec


PROVER = None
def run():
    global PROVER
    pv = B.arg("--prover", "bpbase2w@8301"); m, port = pv.split("@"); B.ARMS[pv] = dict(url=f"http://localhost:{port}/v1", model=m); PROVER = pv
    st = {y["tid"]: y for y in jl(f"{LOOP}/status.jsonl") if y.get("final")}
    tids = [int(x) for x in B.arg("--tids", "").split(",") if x] or sorted(t for t, y in st.items() if not y.get("solved"))
    conds = B.arg("--conds", "i,ii,iii").split(","); extra = e0_proofs(B.arg("--e0", "").split(",")) if "ii" in conds else {}
    done = {(y["tid"], y["cond"]) for y in jl(RESF) if not y.get("capped") and not y.get("error")}
    jobs = [(t, c) for t in tids for c in conds if (t, c) not in done]; random.Random(20270101).shuffle(jobs)
    print(f"E1: {len(jobs)} jobs ({len(tids)} theorems x {conds}); tag spent ${tag_spent():.2f} of cap ${CAP}", flush=True)
    def one(job):
        t, c = job
        try: rec = alone(t) if c == "iii" else look_again(t, c, extra)
        except Exception as e: rec = dict(tid=t, cond=c, error=f"{type(e).__name__}: {e}"[:300])
        with lock, open(RESF, "a") as f: f.write(json.dumps(rec) + "\n")
        print("E1", t, c, "SOLVED " + str(rec.get("path")) if rec.get("solved") else ("CAPPED" if rec.get("capped") else ("ERROR " + rec["error"] if rec.get("error") else "fail")),
              f"calls {rec.get('calls')} ${rec.get('usd')}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs))


def report():
    from scipy.stats import binomtest
    R = {}
    for y in jl(RESF):
        if not y.get("capped") and not y.get("error"): R[(y["tid"], y["cond"])] = y
    if UNCUT:                                                # (iii) has no board: its first-run rows are reused
        for y in jl(f"{OUT}/res.jsonl"):
            if y["cond"] == "iii" and not y.get("capped") and not y.get("error"): R[(y["tid"], "iii")] = y
    tids = sorted({t for t, _ in R})
    for c in ("iii", "i", "ii"):
        S = [R[(t, c)] for t in tids if (t, c) in R]
        print(f"({c}) n={len(S)} solved {sum(y['solved'] for y in S)} paths {dict(collections.Counter(y['path'] for y in S if y['solved']))} "
              f"${sum(y['usd'] for y in S):.2f}")
    for a, b in (("ii", "i"), ("i", "iii")):
        both = [t for t in tids if (t, a) in R and (t, b) in R]
        x = sum(R[(t, a)]["solved"] and not R[(t, b)]["solved"] for t in both); y = sum(R[(t, b)]["solved"] and not R[(t, a)]["solved"] for t in both)
        print(f"McNemar ({a}) vs ({b}): n={len(both)} discordant {x}:{y}, exact p={binomtest(x, x + y).pvalue if x + y else 1.0:.4f}")


def e0asm():
    """E0 secondary 'plans completed, theorems solved after assembly and audit': per E0 arm, add that arm's verified open-lemma proofs
    (attack rows, --e0 files; RL rollout successes, --rollouts FILE) to each of the 34 boards, and assemble any plan that is then
    complete; audit as every solve. No frontier call. -> runs/bp/rt/E0/assemble.jsonl"""
    Bd = json.load(open(os.path.join(B.ROOT, "runs/bp/rt/E0/boards.json"))); out = os.path.join(B.ROOT, "runs/bp/rt/E0/assemble.jsonl")
    rows = [y for f in B.arg("--e0", "runs/bp/rt/E0/attack.jsonl").split(",") for y in jl(os.path.join(B.ROOT, f)) if not y.get("infra")]
    for f in [f for f in B.arg("--rollouts", "").split(",") if f]:
        for y in jl(os.path.join(B.ROOT, f)): rows.append(dict(y, proofs=[y["proof"]] if y.get("proof") else []))
    arms = sorted({y["arm"] for y in rows if y.get("arm") not in (None, "base")}) + ["base"]
    for arm in arms:
        P = collections.defaultdict(list)
        for y in rows:
            if y.get("arm") != arm: continue
            for q in y.get("proofs") or []:
                if q and q not in P[(y["tid"], y["lemma"])]: P[(y["tid"], y["lemma"])].append(q)
        for tid in sorted(int(t) for t, b in Bd.items() if not b["setaside"]):
            st = {y["tid"]: y for y in jl(f"{LOOP}/status.jsonl") if y.get("final")}
            th0 = board(tid); RS0 = th0.resolve(); th = board(tid, P); RS = th.resolve()
            plans0 = sum(1 for pl in th0.plans() if pl["steps"] and all(n in RS0 for n in pl["steps"]))
            plans1 = sum(1 for pl in th.plans() if pl["steps"] and all(n in RS for n in pl["steps"]))
            rec = dict(arm=arm, tid=tid, new_verified=sum(1 for n in RS if n not in RS0), plans_before=plans0, plans_after=plans1,
                       solved_before=bool(st.get(tid, {}).get("solved")), solved=False)
            if F.THM in RS and not rec["solved_before"]:
                y = th.try_solve()
                if y.get("solved"):
                    lib, tp, t, r = F.tinfo(th.x); why = audit(th, y["src"], t["name"]); rec.update(solved=not why, audit=why, src=y["src"])
            with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
        print("E0 assemble", arm, "new verified", sum(1 for y in jl(out) if y["arm"] == arm and y["new_verified"]),
              "solved", [y["tid"] for y in jl(out) if y["arm"] == arm and y["solved"]], flush=True)


def e0scan():
    """every plan on every board with E0's new proofs pooled over arms (all trained arms; trained + base), including the set-aside
    boards' sweep rows and RL rollout successes on open lemmas: new verified lemmas, complete plans, theorem resolved, closest plan."""
    R = B.ROOT
    rows = [y for f in ("runs/bp/rt/E0/attack.jsonl", "runs/bp/rt/E0/sweep_attack.jsonl") for y in jl(os.path.join(R, f)) if not y.get("infra")]
    rows += [dict(y, proofs=[y["proof"]]) for y in jl(os.path.join(R, "runs/bp/rt/E0/rollouts_all.jsonl")) if y.get("kind") == "open"]
    def P_of(sel):
        P = collections.defaultdict(list)
        for y in rows:
            if sel(y.get("arm", "")):
                for q in y.get("proofs") or []:
                    if q not in P[(y["tid"], y["lemma"])]: P[(y["tid"], y["lemma"])].append(q)
        return P
    for g, P in {"trained": P_of(lambda a: a != "base"), "trained+base": P_of(lambda a: True)}.items():
        for tid in sorted({y["tid"] for y in rows}):
            th0 = board(tid); RS0 = th0.resolve(); th = board(tid, P); RS = th.resolve(); new = [n for n in RS if n not in RS0]
            if not new: continue
            near = min(((pl["id"], [d for d in pl["deps"] if d not in RS]) for pl in th.plans()), key=lambda x: len(x[1]))
            print(json.dumps(dict(pool=g, tid=tid, new=new, complete=[pl["id"] for pl in th.plans() if all(d in RS for d in pl["deps"])],
                                  thm_before=F.THM in RS0, thm_after=F.THM in RS, closest=near[0], closest_missing=near[1])), flush=True)


if __name__ == "__main__":
    {"run": run, "report": report, "e0asm": e0asm, "e0scan": e0scan}[sys.argv[1]]()
