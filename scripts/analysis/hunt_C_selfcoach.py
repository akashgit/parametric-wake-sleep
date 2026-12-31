"""Track C: does the protocol's breakdown depend on the small prover? PRE-REGISTERED in docs/self_extension/PREREG_SELFCOACH.md
(31 Dec 2026). Read that first. Functions marked COPY are copied from scripts/analysis/adaptive3.py (read only); changes are marked.
Modes (outputs in runs/bp/hunt/C/):
  step0                 Opus attempts (8, early stop) the pieces the prover failed and the coach then split (t28: 3, t35: 4)
  selfcoach --rep K     the adaptive3 loop on t28 with NO small prover: Opus's own practice (opus_task(..., 2)) replaces it
  replay                a fresh Opus gets only the winning t28 tree's statements and must prove everything (8 attempts)
  report                numbers for RESULTS.md
Env: LEAN_REMOTE=rhbuild.minic LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=24."""
import collections, concurrent.futures as cf, json, os, re, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
MODE = sys.argv[1]
OUT = os.path.join(B.ROOT, "runs/bp/hunt/C"); os.makedirs(OUT, exist_ok=True)
A3 = os.path.join(B.ROOT, "runs/bp/adapt3/main"); A2 = os.path.join(B.ROOT, "runs/bp/adapt2/main")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
NATT, MAXIT, MAXW, ROUNDS = 2, 10, 3, 8          # Opus practice attempts per piece per round; adaptive3's MAXIT, MAXW; round budget
THM = "@thm"; lock = threading.Lock(); RUNS = {}; PENDING = {}
PRE = {}                                         # CHANGE: no pre-existing (prover) pieces
TRACK_CAP, REP_CAP, STEP0_CAP, STEP2_CAP = 49.0, 11.0, 10.0, 5.0
D = OUT                                          # state dir of the current mode (selfcoach: OUT/repK)
LADDER = dict(out=13735, ctx=20862, cost=0.328)  # adaptive3's TEACH: mean Opus usage per ladder call (same ladder reused here)
PROTOCOL_T28 = dict(tot=264863, out=48836, cost=1.38, coach_tot=173420, coach_out=23073, coach_cost=0.67)   # adapt3 omatch.jsonl, t28


def W(name, rec):
    with lock, open(f"{D}/{name}", "a") as f: f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- budget
class BudgetStop(Exception): pass


def ledger_spent(prefix):
    tot = 0.0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if str(r.get("tag", "")).startswith(prefix): tot += r.get("cost", 0)
    return tot


def guard(cap):
    if ledger_spent("hunt_C") >= TRACK_CAP: raise BudgetStop(f"Track C total reached ${TRACK_CAP}")
    if ledger_spent(os.environ["OPUS_TAG"]) >= cap: raise BudgetStop(f"{os.environ['OPUS_TAG']} reached ${cap}")


def opus_call(prompt, cap):
    guard(cap); B._ouse.all = []; o = B.opus(prompt); return o or "", list(B._ouse.all)


def check1(t, prefix, p):
    """B.check of one candidate; an INFRA result is re-checked (the same proof), never counted as an attempt."""
    for k in range(4):
        ok, err = B.check(t, prefix, [p])[0]
        if not err.startswith("INFRA"): return ok, err
        time.sleep(60 * (k + 1))
    return ok, err


def opus_task_r(t, prefix, lib, rounds, cap):
    """B.opus_task (same prompt, same history format, stop at the first success) + budget guard + INFRA re-checks + every billed call."""
    code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
    hist, att, use, err = [], [], [], ""
    for r in range(rounds):
        try: o, u = opus_call(prompt + "".join(hist), cap)
        except BudgetStop as e: return dict(ok=False, why=f"BUDGET {e}", rounds=r, att=att, use=use, budget=True)
        use += u; p = B.extract(o, t["name"])
        ok, err = check1(t, prefix, p)
        if ok: return dict(ok=True, proof=p, rounds=r + 1, att=att, use=use)
        if err.startswith("INFRA"): return dict(ok=False, why=err, rounds=r + 1, att=att, use=use, infra=True)
        att.append(dict(proof=p, err=(err or "no proof found")[:3000]))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    return dict(ok=False, why=err[:400], rounds=rounds, att=att, use=use)


def usum(us): return dict(ctx=sum(u["ctx"] for u in us), out=sum(u["out"] for u in us), tot=sum(u["ctx"] + u["out"] for u in us),
                          cost=round(sum(u["cost"] for u in us), 4), calls=len(us))


# ---------------------------------------------------------------- COPY (adaptive3): data, trees, resolution, contexts
def run_data(run):
    with lock:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd)
            RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                             L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")})
        return RUNS[run]


def tinfo(x):
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; r = Dd["L"][x["key"]]
    tp, _ = T.context(t, Dd["tasks"], Dd["order"]); lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"])
    return lib, tp, t, r


def tree(): return json.load(open(f"{D}/tree.json")) if os.path.exists(f"{D}/tree.json") else {}
def save_tree(tr):
    with lock:
        json.dump(tr, open(f"{D}/tree.json.tmp", "w")); os.replace(f"{D}/tree.json.tmp", f"{D}/tree.json")
def ttree(tr, tid): return tr.setdefault(str(tid), {"order": {}, "nodes": {}, "asm": {}, "routes": []})
def uses(name, proof): return re.search(r"(?<![\w'])" + re.escape(name) + r"(?![\w'])", proof) is not None


def stmt_of(x, tr, n):
    for s, st in tinfo(x)[3]["steps"]:
        if s == n: return st
    return ttree(tr, x["tid"])["nodes"][n]["stmt"]


def all_nodes(x, tr):
    tt = ttree(tr, x["tid"]); out = []
    for s in x["steps"]: out += tt["order"].get(s, []) + [s]
    for rt in tt["routes"]: out += tt["order"].get(rt["id"], [])
    return out


def prover_proofs(arms, upto):
    P = collections.defaultdict(list)
    for r in jl(f"{D}/res.jsonl"):
        if r["arm"] in arms and r["round"] <= upto:
            for p in r.get("proofs", []):
                if p not in P[(r["tid"], r["item"])]: P[(r["tid"], r["item"])].append(p)
    return P


def resolve(x, tr, PP, bad=frozenset()):
    """COPY; CHANGE: practice proofs (Opus's, in place of the prover's) carry the source label "practice"."""
    tid = x["tid"]; tt = ttree(tr, tid); pre = PRE.get(str(tid), {}); RS = {}; seen = []; pend = PENDING[tid] = {}
    for n in all_nodes(x, tr):
        dd = lambda p: [m for m in seen if uses(m, p)]
        opts = [("practice", p, dd(p)) for p in PP.get((tid, n), [])] + [("pre", p, dd(p)) for p in pre.get(n, [])]
        opts += [("opus" if not a["deps"] else "asm", a["proof"], a["deps"]) for a in reversed(tt["asm"].get(n, []))]
        for src, p, deps in opts:
            if (n, p) not in bad and all(d in RS for d in deps): RS[n] = (src, p, deps); break
        if n not in RS:
            miss = [[d for d in deps if d not in RS] for src, p, deps in opts if src in ("practice", "pre") and (n, p) not in bad]
            if miss: pend[n] = min(miss, key=len)
        seen.append(n)
    if all(s in RS for s in x["steps"]) and (THM, "ladder") not in bad: RS[THM] = ("ladder", None, list(x["steps"]))
    else:
        for rt in reversed(tt["routes"]):
            if (THM, rt["id"]) not in bad and all(d in RS for d in rt["deps"]): RS[THM] = (rt["id"], rt["proof"], rt["deps"]); break
    return RS


def node_ctx(x, tr, n, allowed=None):
    lib, tp, t, r = tinfo(x); names = [s for s, _ in r["steps"]]; tt = ttree(tr, x["tid"])
    g = n if n in names else tt["nodes"][n]["step"]; lst = tt["order"].get(g, [])
    pre = lst if n == g else lst[:lst.index(n)]; pre = [m for m in pre if allowed is None or m in allowed]
    facts = r["steps"][:names.index(g)] if g in names else [(s, st) for s, st in r["steps"] if allowed is None or s in allowed]
    ctx = tp + ("\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in facts) if facts else "")
    ctx += ("\n\n" + "\n\n".join(tt["nodes"][m]["stmt"] + " := by\n  sorry" for m in pre) if pre else "")
    return lib, ctx


def last_bad(tid):
    ys = [y for y in jl(f"{D}/solved.jsonl") if y["arm"] == "O" and y["tid"] == tid and not y.get("infra")]
    return frozenset(tuple(b) for b in (max(ys, key=lambda y: y["round"]).get("bad") or [])) if ys else frozenset()


def solved(upto): return {y["tid"] for y in jl(f"{D}/solved.jsonl") if y["arm"] == "O" and y["round"] <= upto and y["solved"]}


def blocking(x, tr, RS, cap):
    tt = ttree(tr, x["tid"])
    if THM in RS: return []
    pend = PENDING.get(x["tid"], {})
    def deepest(n, seen):
        if n in seen: return []
        seen.add(n)
        if n in pend: return [m for d in pend[n] for m in deepest(d, seen)]
        ent = tt["asm"].get(n, [])
        if not ent: return [n]
        unres = [d for d in ent[-1]["deps"] if d not in RS]
        return [n] if not unres else [m for d in unres for m in deepest(d, seen)]
    roots = [rt["deps"] for rt in reversed(tt["routes"][-1:])] + [x["steps"]] + [rt["deps"] for rt in reversed(tt["routes"][:-1])]
    lists = []
    for deps in roots:
        L_ = []
        for s in deps:
            if s not in RS: L_ += [m for m in deepest(s, set()) if m not in L_]
        lists.append(L_)
    items = []
    for k in range(max([len(L_) for L_ in lists] + [0])):
        for L_ in lists:
            if k < len(L_) and L_[k] not in items: items.append(L_[k])
    return items[:cap]


# ---------------------------------------------------------------- COPY (adaptive3): coach
COACH = """You are the COACH of a small automated Lean prover (a 7B model) on one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. You failed this theorem on your own in 8 earlier attempts with Lean's feedback. Instead, a PLAN is being completed piece by piece: a ladder of stepping-stone lemmas plus a proof of the theorem from them, and possibly alternative ROUTES (other proofs of the theorem from other lemmas). The prover writes SHORT proofs well (`simp`, `rw`, `exact`, `apply`, `constructor`, `linarith`, `nlinarith`, `omega`, `ring`, `field_simp`, `positivity`, `aesop`, a named lemma) but cannot plan; every round it attempts every open piece {n} times, and Lean checks everything.

Below is the plan so far as Lean code. Every piece is marked PROVED or NOT PROVED. A piece with smaller lemmas listed right before it, marked "proof from its lemmas checked", becomes proved as soon as those lemmas are proved. The theorem is proved as soon as its ladder OR any one route has all its pieces proved.

The WORK ITEMS after the code are the deepest unproved pieces that block the theorem. For each one, read the prover's exploration (its attempts with Lean's errors, and what it proved nearby), then do ONE of:
(a) PROVE it yourself: if the exploration and the proved pieces show you a way, write the item with a complete proof.
(b) SPLIT it: write at most 4 NEW smaller lemmas named `<item>_r{R}_1`, `<item>_r{R}_2`, ... (where <item> is the item's name), each followed by `:= by sorry`, then the item with its statement unchanged and a complete proof that uses them. Each new lemma must be TRUE, stated with every hypothesis it needs, and clearly easier than the item (never a restatement or generalisation of it); aim for lemmas the prover can do in a few lines, guided by where its attempts fail.
(c) SKIP it, if you write a ROUTE (below) that avoids it.
New lemmas are inserted right before the item, so everything before the item is in scope (same `variable`s, `open`s, namespaces).

ROUTE (optional, at most one): if a blocking piece looks false, or hopeless for the prover, write a NEW proof of the theorem that avoids it: at most 4 NEW lemmas named `{thm}_route{R}_1`, ... (each `:= by sorry`), then the theorem `{thm}` with its statement unchanged and a complete proof using only these new lemmas, the ladder steps and the pieces shown (prefer PROVED ones), and Mathlib. Route lemmas come after all ladder steps, so every ladder step is in scope. The same rules apply: true, fully stated, clearly easier, provable in a few lines.

Output, for each work item in the order given: a line `### ITEM <name>` followed by exactly one ```lean4 code block, or by the word SKIP. Then, if you write a route: a line `### ROUTE` followed by exactly one ```lean4 code block. Use only names that exist. No `sorry` except as the proofs of new lemmas; no `admit`, `native_decide` or new axioms."""


def plan_code(x, tr, RS):
    lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); s = []
    mark = lambda n: "PROVED" if n in RS else ("NOT PROVED (proof from its lemmas checked)" if tt["asm"].get(n) and any(a["deps"] for a in tt["asm"][n]) else "NOT PROVED")
    for st_name, st in r["steps"]:
        for m in tt["order"].get(st_name, []): s.append(f"{tt['nodes'][m]['stmt']} := by sorry  -- {mark(m)}")
        s.append(f"{st} := by sorry  -- {mark(st_name)}")
    s.append(f"-- the theorem from its ladder:\n{t['stmt']} :={r['assembly'].rstrip()[:3000]}")
    for rt in tt["routes"]:
        s.append(f"-- ROUTE {rt['id']} (round {rt['round']}): another proof of the theorem; pieces it uses: " + ", ".join(f"{d} ({'PROVED' if d in RS else 'NOT PROVED'})" for d in rt["deps"]))
        for m in tt["order"].get(rt["id"], []): s.append(f"{tt['nodes'][m]['stmt']} := by sorry  -- {mark(m)}")
        s.append(f"-- the theorem via route {rt['id']}:\n{t['stmt']} :={rt['proof'].rstrip()[:3000]}")
    return lib[-4000:] + tp[-14000:] + "\n\n" + "\n\n".join(s)


def exploration(x, tr, n, RS):
    """COPY; CHANGE: the records are Opus's practice (arm O), not the provers' (P, S); no clean-round prover info."""
    tid = x["tid"]; recs = [y for y in jl(f"{D}/res.jsonl") if y["tid"] == tid and y["item"] == n and y["arm"] == "O"]
    tries = sum(y["n"] for y in recs) + x.get("tries", {}).get(n, 0); ok = sum(y["npass"] for y in recs)
    out = [f"Exploration for `{n}`: {ok}/{tries} prover attempts passed so far."]
    fs = [f for y in recs for f in y.get("fails", [])][-2:]
    for p, e in fs: out.append(f"A failed prover attempt:\n```lean4\n{p[:1500]}\n```\nLean: {e[:600]}")
    if not fs and x.get("errs", {}).get(n): out.append("Lean's errors on earlier prover attempts: " + " | ".join(e[:400] for e in x["errs"][n]))
    tt = ttree(tr, tid); g = n if n in x["steps"] else tt["nodes"][n]["step"]
    near = [m for m in tt["order"].get(g, []) + [g] if m in RS and RS[m][0] == "practice" and m != n][-4:]
    for m in near: out.append(f"The prover proved `{m}` with:\n```lean4\n{RS[m][1].strip()[:600]}\n```")
    return "\n".join(out)


def compile_new0(head, lem, final_stmt, proof):
    for attempt in range(2):
        line = head.count("\n") + 1; src = head; ranges = []
        for l in lem:
            blk = l["stmt"] + " := by\n  sorry\n\n"; ranges.append((l["name"], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        a0 = line; src += final_stmt + " :=" + proof.rstrip() + "\n"
        rc, o = B.lean(src)
        if o == "error: timeout" or o.startswith("error: ssh"): return lem, "INFRA"
        errs = T.errors_after(o, head.count("\n") + 1)
        if rc != 0 and not errs: return lem, "INFRA lean exited without errors"
        bad = {nm for nm, a, b in ranges if any(a <= l_ <= b for l_, _ in errs)}
        ae = [e for l_, e in errs if l_ >= a0]
        sor = any(int(m.group(1)) >= a0 for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o))
        if bad and not ae and attempt == 0: lem = [l for l in lem if l["name"] not in bad]; continue
        if ae or sor or bad:
            return lem, "; ".join([e.split(": error", 1)[-1][:300] for e in ae[:3]] + (["the proof is incomplete (sorry)"] if sor else []) +
                                  [f"lemma {nm} does not compile" for nm in bad])
        return lem, ""
    return lem, "lemmas do not compile"


def compile_new(head, lem, final_stmt, proof):
    """CHANGE: an INFRA result is re-run (deterministic check), up to 3 times."""
    for k in range(3):
        l2, err = compile_new0(head, lem, final_stmt, proof)
        if not err.startswith("INFRA"): return l2, err
        time.sleep(60 * (k + 1))
    return l2, err


def parse_block(block, target, prefix):
    lem, proof = [], None
    for b in B.blocks(block):
        sd = B.split_decl(b)
        if not sd: continue
        m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if not m: continue
        if T.short(m.group(1)) == T.short(target): proof = sd[2]
        elif T.short(m.group(1)).startswith(prefix): lem.append(dict(name=T.short(m.group(1)), stmt=(sd[0] + sd[1]).rstrip()))
    return lem[:4], proof


def check_item(x, tr, n, block, prefix):
    lem, proof = parse_block(block, n, prefix)
    if proof is None: return None, None, [], [], "no proof of the item in the block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, None, [], [], "banned keyword in the item's proof"
    lib, ctx = node_ctx(x, tr, n); lem, err = compile_new(ctx + "\n\n", lem, stmt_of(x, tr, n), proof)
    if err: return None, None, [], [], err
    tt = ttree(tr, x["tid"]); g = n if n in x["steps"] else tt["nodes"][n]["step"]; lst = tt["order"].get(g, [])
    earlier = lst if n == g else lst[:lst.index(n)]
    if g not in x["steps"]: earlier = list(x["steps"]) + earlier
    else: earlier = earlier + list(x["steps"][:x["steps"].index(g)])
    deps = [m for m in earlier + [l["name"] for l in lem] if uses(m, proof)]
    return ("split" if lem else "prove"), proof, lem, deps, ""


def check_route(x, tr, block, Rr):
    lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); thm = T.short(t["name"])
    lem, proof = parse_block(block, t["name"], f"{thm}_route{Rr}_")
    if proof is None: return None, "no proof of the theorem in the ROUTE block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, "banned keyword in the route's proof"
    known = [n for n in all_nodes(x, tr) if n not in x["steps"]]
    head = tp + "\n\n" + "".join(st + " := by\n  sorry\n\n" for _, st in r["steps"]) + "".join(tt["nodes"][m]["stmt"] + " := by\n  sorry\n\n" for m in known)
    lem, err = compile_new(head, lem, t["stmt"], proof)
    if err: return None, err
    deps = [m for m in list(x["steps"]) + known + [l["name"] for l in lem] if uses(m, proof)]
    return dict(lem=lem, proof=proof, deps=deps), ""


def coach_round(x, tr, R):
    """COPY of adaptive3's coach `one(x)` for one theorem; CHANGES: {n} = NATT, practice records instead of prover records, budget guard."""
    tid = x["tid"]; thm = T.short(tinfo(x)[2]["name"])
    RS = resolve(x, tr, prover_proofs(("O",), R - 1), bad=last_bad(tid)); items = blocking(x, tr, RS, MAXW)
    if not items: return None
    head = COACH.replace("{n}", str(NATT)).replace("{R}", str(R)).replace("{thm}", thm)
    plan = plan_code(x, tr, RS); expl = {n: exploration(x, tr, n, RS) for n in items}
    os.makedirs(f"{D}/prompts", exist_ok=True); os.makedirs(f"{D}/answers", exist_ok=True)
    json.dump(dict(head=head, plan=plan, expl=expl), open(f"{D}/prompts/c{R}.json", "w"))
    prompt = head + "\n\n```lean4\n" + plan + "\n```\n\nWORK ITEMS:\n" + "\n\n".join(f"{k + 1}. `{n}`\n" + expl[n] for k, n in enumerate(items))
    rec = dict(tid=tid, round=R, items=items, use=[], calls=[], results={}); todo = list(items) + ["@ROUTE"]; hist = ""; answers = []
    for call in range(2):
        try: o, us = opus_call(prompt + hist, REP_CAP)
        except BudgetStop as e:
            rec["budget"] = str(e)
            if call == 0: W("coach.jsonl", rec); raise
            break
        answers.append(o); rec["calls"] += us
        rec["use"].append(dict(ctx=sum(u["ctx"] for u in us), out=sum(u["out"] for u in us), cost=round(sum(u["cost"] for u in us), 4), billed=len(us)))
        secs = {}
        for m in re.finditer(r"###\s*(?:ITEM\s+(\S+)|(ROUTE))[^\n]*\n(.*?)(?=###\s*(?:ITEM|ROUTE)|\Z)", o or "", re.S):
            secs["@ROUTE" if m.group(2) else m.group(1).strip("` ")] = m.group(3)
        errs = {}
        for n in todo:
            sec = secs.get("@ROUTE") if n == "@ROUTE" else next((v for k_, v in secs.items() if k_ != "@ROUTE" and T.short(k_) == T.short(n)), None)
            if n == "@ROUTE" and sec is None: continue
            if n != "@ROUTE" and sec is not None and sec.strip().upper().startswith("SKIP"): rec["results"][n] = dict(kind="skip"); continue
            cbs = re.findall(r"```lean4?\n(.*?)```", sec or "", re.S)
            if not cbs: errs[n] = "no ```lean4 block under `### " + ("ROUTE" if n == "@ROUTE" else "ITEM " + n) + "`"; continue
            if n == "@ROUTE":
                rt, err = check_route(x, tr, cbs[-1], R)
                if err.startswith("INFRA"): rec["infra"] = True; break
                if err: errs[n] = err; continue
                tt = ttree(tr, tid); rid = f"@route{R}"
                while any(r_["id"] == rid for r_ in tt["routes"]): rid += "b"
                tt["order"][rid] = [l["name"] for l in rt["lem"] if l["name"] not in tt["nodes"]]
                for l in rt["lem"]:
                    if l["name"] not in tt["nodes"]: tt["nodes"][l["name"]] = dict(stmt=l["stmt"], parent=THM, step=rid, round=R, depth=1)
                tt["routes"].append(dict(id=rid, round=R, proof=rt["proof"], deps=rt["deps"]))
                save_tree(tr); rec["route"] = dict(kind="route", n_lemmas=len(rt["lem"]), deps=rt["deps"]); continue
            kind, proof, lem, deps, err = check_item(x, tr, n, cbs[-1], f"{T.short(n)}_r{R}_")
            if err.startswith("INFRA"): rec["infra"] = True; break
            if err: errs[n] = err; continue
            tt = ttree(tr, tid); g = n if n in x["steps"] else tt["nodes"][n]["step"]; lst = tt["order"].setdefault(g, [])
            for l in lem:
                if l["name"] in tt["nodes"]: continue
                d0 = 0 if n in x["steps"] else tt["nodes"][n]["depth"]
                tt["nodes"][l["name"]] = dict(stmt=l["stmt"], parent=n, step=g, round=R, depth=d0 + 1)
                lst.insert(len(lst) if n == g else lst.index(n), l["name"])
            tt["asm"].setdefault(n, []).append(dict(round=R, proof=proof, deps=deps, kind=kind))
            save_tree(tr); rec["results"][n] = dict(kind=kind, n_lemmas=len(lem), deps=deps)
        if rec.get("infra") or not errs or call == 1:
            for n, e in errs.items():
                if n == "@ROUTE": rec["route"] = dict(kind="failed", err=e[:400])
                else: rec["results"][n] = dict(kind="failed", err=e[:400])
            break
        todo = list(errs)
        hist = "\n\nYour answer:\n" + (o or "")[-8000:] + "\n\nThese did not compile:\n" + "\n".join(f"- `{'ROUTE' if n == '@ROUTE' else n}`: {e[:500]}" for n, e in errs.items()) + \
               "\nFix them. Output only these, same format (`### ITEM <name>` or `### ROUTE`, then one ```lean4 block each)."
    open(f"{D}/answers/c{R}.txt", "a").write("\n\n======== REPAIR CALL ========\n\n".join(answers))
    W("coach.jsonl", rec)
    log(f"coach r{R}: " + ", ".join(f"{n[-30:]}={v['kind']}" for n, v in rec["results"].items()) +
        (f", ROUTE={rec['route']['kind']}" if rec.get("route") else "") + (" INFRA" if rec.get("infra") else "") + f" (${usum(rec['calls'])['cost']:.2f})")
    if rec.get("budget"): raise BudgetStop(rec["budget"])
    return rec


# ---------------------------------------------------------------- Opus practice (replaces the provers)
def items_for(x, tr, upto):
    tid = x["tid"]
    if tid in solved(upto): return []
    RS = resolve(x, tr, prover_proofs(("O",), upto), bad=last_bad(tid)); tt = ttree(tr, tid)
    if THM in RS: return []
    blk = set(blocking(x, tr, RS, 99)); cand = [n for n in all_nodes(x, tr) if n not in RS and n not in PENDING.get(tid, {})]
    key = lambda n: (n not in blk, -(tt["nodes"][n]["depth"] if n in tt["nodes"] else 0), -(tt["nodes"][n]["round"] if n in tt["nodes"] else 0))
    return sorted(cand, key=key)[:MAXIT]


def practice_round(x, tr, R):
    tid = x["tid"]; doneR = {y["item"] for y in jl(f"{D}/res.jsonl") if y["round"] == R}
    allowedRS = resolve(x, tr, prover_proofs(("O",), R - 1), bad=last_bad(tid)); items = items_for(x, tr, R - 1)
    stop = []
    def one(item):
        if item in doneR: return
        st = stmt_of(x, tr, item); lib, ctx = node_ctx(x, tr, item, set(allowedRS)); t0 = time.time()
        m = opus_task_r(dict(name=item, stmt=st), ctx, lib, NATT, REP_CAP)
        if m.get("budget"): stop.append(m["why"])
        if m.get("budget") and not m["use"]: return
        rec = dict(arm="O", round=R, tid=tid, item=item, n=max(1, len(m["att"]) + int(m["ok"])), npass=int(m["ok"]), proofs=[m["proof"]] if m["ok"] else [],
                   fails=[(a["proof"] or "", a["err"][:600]) for a in m["att"]][-2:], use=m["use"], secs=round(time.time() - t0),
                   **({"infra": True, "why": m["why"][:200]} if m.get("infra") else {}), **({"budget": True} if m.get("budget") else {}))
        W("infra.jsonl" if rec.get("infra") else "res.jsonl", rec); log(f"practice r{R} {item[-40:]}: {'PROVED' if m['ok'] else 'failed'} in {rec['n']} ({usum(m['use'])['cost']:.2f}$)")
    log(f"practice r{R}: {len(items)} items {items}")
    with cf.ThreadPoolExecutor(MAXIT) as ex: list(ex.map(one, items))
    if stop: raise BudgetStop(stop[0])
    open(f"{D}/practice_{R}.done", "w").write("")


# ---------------------------------------------------------------- COPY (adaptive3): solve, audit
def build_src(x, tr, RS):
    lib, tp, t, r = tinfo(x); need = set()
    def mark(n):
        if n in need: return
        need.add(n)
        for d in RS[n][2]: mark(d)
    for d in RS[THM][2]: mark(d)
    head = tp + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
    for n in all_nodes(x, tr):
        if n not in need: continue
        blk = stmt_of(x, tr, n) + " :=" + RS[n][1].rstrip() + "\n\n"; ranges.append((n, RS[n][1], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
    src += t["stmt"] + " :=" + (r["assembly"] if RS[THM][0] == "ladder" else RS[THM][1]).rstrip() + "\n"
    return head, src, ranges, line


def try_solve(x, tr, upto):
    PP = prover_proofs(("O",), upto); bad = set()
    for it in range(8):
        RS = resolve(x, tr, PP, bad=frozenset(bad))
        if THM not in RS: return dict(solved=False, left=[s for s in x["steps"] if s not in RS], bad=sorted(map(list, bad), key=str))
        head, src, ranges, a0 = build_src(x, tr, RS)
        rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
        if o == "error: timeout" or o.startswith("error: ssh"): return dict(solved=False, infra=True)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        if rc == 0 and not errs and not sor and not o.startswith("error:"):
            return dict(solved=True, via=RS[THM][0], src=src[len(head) - 1:], sources=dict(collections.Counter(RS[n][0] for n, _, _, _ in ranges)),
                        pieces={n: RS[n][0] for n, _, _, _ in ranges})
        badn = [(n, p) for n, p, a, b in ranges if any(a <= l_ <= b for l_, _ in errs) or any(a <= int(m.group(1)) <= b for m in sor)]
        if badn: bad |= set(badn)
        elif errs or sor: bad.add((THM, RS[THM][0]))
        else: return dict(solved=False, why=o[-200:], bad=sorted(map(list, bad), key=str))
    return dict(solved=False, why="gave up after 8 repairs", bad=sorted(map(list, bad), key=str))


def decls_of(src):
    ds = [B.split_decl(b) for b in B.blocks(src.strip("\n")) if B.split_decl(b)]
    return [(re.search(r"(?:theorem|lemma)\s+(\S+)", d[0]).group(1), d) for d in ds]
nz = lambda q: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", q, flags=re.S)).strip()


def real_head(x):
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
    return (real[:m.start()] if m else real) + "\n\n"


STD = {"propext", "Classical.choice", "Quot.sound"}
def compile_check(head, src, names, extra_ok=frozenset(), sorry_from=None):
    """COPY; CHANGE: optional extra allowed axioms and a line from which `sorry` warnings count (Step 0 pieces have `sorry` facts)."""
    why = []
    rc, o = B.lean(head + src.strip("\n") + "\n\n" + "".join(f"#print axioms {n_}\n" for n_ in names))
    first = head.count("\n") + 1
    if o.startswith("error:"): return ["INFRA " + o[:100]]
    errs = [e.group(0) for e in re.finditer(r":(\d+):\d+: error[^\n]*", o) if int(e.group(1)) >= first]
    sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= (sorry_from or first)]
    if errs: why.append("compile: " + errs[0][:200])
    if sor: why.append(f"{len(sor)} sorry warnings")
    ax = {}
    for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", o):
        for m_ in names:
            if n_ == m_ or n_.endswith("." + m_): ax[m_] = {a.strip() for a in a_.split(",") if a.strip()}
    for n_ in names:
        if n_ not in ax: why.append(f"no axioms output for {n_}")
        elif ax[n_] - STD - set(extra_ok): why.append(f"{n_}: axioms {sorted(ax[n_] - STD - set(extra_ok))}")
    return why


def compile_check_r(*a, **k):
    for i in range(3):
        why = compile_check(*a, **k)
        if not any(w.startswith("INFRA") for w in why): return why
        time.sleep(60 * (i + 1))
    return why


def audit(x, tr, y):
    """COPY of adaptive3's audit `one(y)`."""
    lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); L = dict(r["steps"]); why = []
    dl = decls_of(y["src"]); names = [n_ for n_, _ in dl]
    if T.short(names[-1]) != T.short(t["name"]) or nz(dl[-1][1][0] + dl[-1][1][1]) != nz(t["stmt"]): why.append("theorem statement differs")
    for n_, d in dl[:-1]:
        want = L.get(n_) or tt["nodes"].get(n_, {}).get("stmt")
        if want is None: why.append(f"unknown declaration {n_}")
        elif nz(d[0] + d[1]) != nz(want): why.append(f"{n_} statement differs")
    if y.get("via", "ladder") == "ladder" and [s_ for s_ in x["steps"] if s_ not in names]: why.append("ladder steps missing")
    if B.S.BANNED.search(B.S.strip_comments(y["src"])): why.append("banned token")
    why += compile_check_r(real_head(x), y["src"], names)
    return why


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"; print(line, flush=True)
    with lock, open(f"{D}/log.txt", "a") as f: f.write(line + "\n")


def t28():
    x = next(y for y in json.load(open(f"{A3}/targets.json")) if y["tid"] == 28)
    return dict(x, tries={}, errs={}, open=list(x["steps"]))          # CHANGE: no clean-round prover information


# ---------------------------------------------------------------- dry run (no Opus, no Lean): contexts and items
if MODE == "dry":
    for tid, src_dir, n, sr in ((28, A3, "star_sqrtNegDInE_step2_r1_2_r2_2", 3), (35, A2, "taylorAtZero_prod_comp_mul_step4_r1_3", 2)):
        x = next(y for y in json.load(open(f"{src_dir}/targets.json")) if y["tid"] == tid); tr = json.load(open(f"{src_dir}/tree.json"))
        print(tid, n, len(tinfo(x)[0]), "lib chars", len(tinfo(x)[1]), "prefix chars")
    D = "/tmp/hunt_C_dry"; os.makedirs(D, exist_ok=True); x = t28(); tr = {}; ttree(tr, 28)
    print("round-0 items", items_for(x, tr, -1)); RS = resolve(x, tr, {}); print("blocking", blocking(x, tr, RS, MAXW))
    print(plan_code(x, tr, RS)[-1500:]); print(exploration(x, tr, "star_sqrtNegDInE_step2", RS))
    sys.exit()


# ---------------------------------------------------------------- Step 0
if MODE == "step0":
    os.environ["OPUS_TAG"] = "hunt_C_step0"
    PIECES = [(28, A3, ["star_sqrtNegDInE_step2", "star_sqrtNegDInE_step2_r1_2", "star_sqrtNegDInE_step2_r1_2_r2_2"]),
              (35, A2, ["taylorAtZero_prod_comp_mul_step4", "taylorAtZero_prod_comp_mul_step4_r1_2", "taylorAtZero_prod_comp_mul_step4_r1_3",
                        "taylorAtZero_prod_comp_mul_step1"])]
    done = {(y["tid"], y["piece"]) for y in jl(f"{OUT}/step0.jsonl") if not y.get("infra") and not y.get("budget")}
    jobs = []
    for tid, src_dir, pieces in PIECES:
        x = next(y for y in json.load(open(f"{src_dir}/targets.json")) if y["tid"] == tid)
        tr = json.load(open(f"{src_dir}/tree.json")); tt = ttree(tr, tid); pre = json.load(open(f"{src_dir}/pre.json")).get(str(tid), {})
        res = [y for y in jl(f"{src_dir}/res.jsonl") if y["tid"] == tid and y["arm"] in ("P", "S")]
        for n in pieces:
            if (tid, n) in done: continue
            sr = min(a["round"] for a in tt["asm"][n] if a["kind"] == "split")          # the coach round that split it
            proved = {y["item"] for y in res if y["round"] <= sr - 1 and y["proofs"]} | set(pre) | \
                     {m for m, ents in tt["asm"].items() for a in ents if a["kind"] == "prove" and a["round"] <= sr - 1}
            existing = {m for m, v in tt["nodes"].items() if v["round"] < sr}
            jobs.append((x, tr, n, sr, proved & existing))
    def one(job):
        x, tr, n, sr, allowed = job; st = stmt_of(x, tr, n); lib, ctx = node_ctx(x, tr, n, allowed); tp = tinfo(x)[1]
        facts = re.findall(r"(?:theorem|lemma)\s+(\S+)", ctx[len(tp):])
        m = opus_task_r(dict(name=n, stmt=st), ctx, lib, 8, STEP0_CAP)
        rec = dict(tid=x["tid"], piece=n, split_round=sr, facts=facts, ok=m["ok"], attempts=len(m["att"]) + int(m["ok"]), proof=m.get("proof"),
                   errs=[a["err"][:300] for a in m["att"]], use=m["use"], tot=usum(m["use"]), infra=m.get("infra", False), budget=m.get("budget", False))
        if m["ok"]:                                   # strict re-check: real file prefix, the same facts as `sorry`
            head = real_head(x); body = ctx[len(tp):].strip("\n"); body = (body + "\n\n") if body else ""
            sf = head.count("\n") + 1 + body.count("\n")      # sorry warnings count only from the piece's own line on
            rec["strict_why"] = compile_check_r(head, body + st + " :=" + m["proof"].rstrip() + "\n", [n],
                                                extra_ok={"sorryAx"} if any(uses(f, m["proof"]) for f in facts) else frozenset(), sorry_from=sf)
            rec["strict_ok"] = not rec["strict_why"]
        W("step0.jsonl", rec)
        log(f"STEP0 t{x['tid']} {n}: {'PROVED at attempt %d' % rec['attempts'] if m['ok'] else 'FAILED %d attempts' % rec['attempts']}"
            f"{' strict ' + str(rec.get('strict_ok')) if m['ok'] else ''} {rec['tot']}")
    with cf.ThreadPoolExecutor(7) as ex: list(ex.map(one, jobs))
    log("STEP0 DONE"); sys.exit()


# ---------------------------------------------------------------- Step 1: the self-coach loop on t28
if MODE == "selfcoach":
    rep = B.arg("--rep", 1); D = f"{OUT}/rep{rep}"; os.makedirs(D, exist_ok=True); os.environ["OPUS_TAG"] = f"hunt_C_step1_rep{rep}"
    x = t28(); tr = tree(); ttree(tr, x["tid"])
    try:
        for R in range(0, ROUNDS + 1):
            if x["tid"] in solved(R - 1): break
            if R >= 1 and not any(c["round"] == R for c in jl(f"{D}/coach.jsonl")): coach_round(x, tr, R)
            if not os.path.exists(f"{D}/practice_{R}.done"): practice_round(x, tr, R)
            if not any(y["round"] == R and not y.get("infra") for y in jl(f"{D}/solved.jsonl")):
                for k in range(3):
                    y = try_solve(x, tr, R)
                    if not y.get("infra"): break
                    time.sleep(120)
                W("solved.jsonl", dict(arm="O", round=R, tid=x["tid"], **y))
                log(f"solve r{R}: " + (f"SOLVED via {y['via']} sources {y['sources']}" if y["solved"] else f"not solved; open steps {y.get('left')}"))
                if y["solved"]:
                    why = audit(x, tr, y); W("audit.jsonl", dict(round=R, ok=not why, why=why)); log(f"AUDIT r{R}: {'ok' if not why else 'FAIL ' + '; '.join(why)[:300]}")
        W("status.jsonl", dict(done=True, solved=x["tid"] in solved(ROUNDS), spent=ledger_spent(os.environ["OPUS_TAG"])))
        log(f"=== SELFCOACH rep{rep} DONE: solved={x['tid'] in solved(ROUNDS)}")
    except BudgetStop as e:
        W("status.jsonl", dict(done=True, budget_stop=str(e), solved=x["tid"] in solved(ROUNDS), spent=ledger_spent(os.environ["OPUS_TAG"])))
        log(f"=== SELFCOACH rep{rep} BUDGET STOP: {e}")
    sys.exit()


# ---------------------------------------------------------------- Step 2: replay from the winning tree's statements only
REPLAY_BRIEF = """You are proving one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. Below: the file up to the theorem (earlier proofs elided as `sorry`; you may use every earlier statement), statements from other files of this part of the development that may help (they are available by name), and then a PLAN: lemma statements, each followed by `:= by sorry`, that lead to the theorem, which comes last.

Prove every lemma of the plan and then the theorem. Rules: no `sorry`, `admit`, `native_decide` or new axioms; do not change any statement; you may add helper lemmas of your own (as `lemma`/`theorem` declarations) before the lemma that needs them. Output exactly one ```lean4 code block containing every lemma with its complete proof, in order, and then the theorem with its complete proof."""

if MODE == "replay":
    os.environ["OPUS_TAG"] = "hunt_C_step2"; D = OUT
    x = t28(); Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    tp, blib = T.context(t, Dd["tasks"], Dd["order"]); lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n" + blib   # the lists Opus alone had
    win = next(y for y in jl(f"{A3}/solved.jsonl") if y["tid"] == 28 and y["solved"] and y["arm"] == "U" and y["round"] == 4)
    plan = [(n_, (d[0] + d[1]).rstrip()) for n_, d in decls_of(win["src"])[:-1]]; PL = {T.short(n_): st for n_, st in plan}
    code = lib + tp + "\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in plan) + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = REPLAY_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
    rec = dict(plan=[n_ for n_, _ in plan], attempts=[], use=[], ok=False); hist = []
    for att in range(8):
        try: o, us = opus_call(prompt + "".join(hist), STEP2_CAP)
        except BudgetStop as e: rec["budget"] = str(e); break
        rec["use"] += us; cbs = re.findall(r"```lean4?\n(.*?)```", o, re.S); why = []
        dl = decls_of(cbs[-1]) if cbs else []
        if not dl: why.append("no lemma/theorem declarations found in your answer")
        thm = [d for n_, d in dl if T.short(n_) == T.short(t["name"])]
        if dl and not thm: why.append(f"the theorem {T.short(t['name'])} is missing")
        if thm and nz(thm[-1][0] + thm[-1][1]) != nz(t["stmt"]): why.append("the theorem's statement was changed")
        for n_, d in dl:
            if T.short(n_) in PL and nz(d[0] + d[1]) != nz(PL[T.short(n_)]): why.append(f"the statement of {T.short(n_)} was changed")
        src = "\n\n".join((d[0] + d[1]).rstrip() + " :=" + d[2].rstrip() for n_, d in dl) + "\n"
        if dl and B.S.BANNED.search(B.S.strip_comments(src)): why.append("banned keyword (sorry/admit/native_decide/axiom)")
        if not why:
            head = tp + "\n\n"; first = head.count("\n") + 1
            for k in range(3):
                rc, out = B.lean(head + src)
                if not (out == "error: timeout" or out.startswith("error: ssh")): break
                time.sleep(60)
            errs = T.errors_after(out, first)
            sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out) if int(m.group(1)) >= first]
            if errs: why += [f"line {l - first + 1}: {e.split(': error', 1)[-1][:300]}" for l, e in errs[:6]]
            if sor: why.append("a declaration uses sorry: " + ", ".join(f"line {int(m.group(1)) - first + 1}" for m in sor[:4]))
            if rc != 0 and not errs and not sor: why.append(f"Lean exited {rc}: {out[-300:]}")
            if not why:                               # strict audit: real file prefix, axioms
                sw = compile_check_r(real_head(x), src, [n_ for n_, _ in dl])
                if sw: why.append("strict check after the real file prefix failed: " + "; ".join(sw)[:600])
                else: rec.update(ok=True, src=src, used_plan=[n_ for n_ in PL if any(T.short(m_) == n_ for m_, _ in dl)],
                                 extra=[T.short(m_) for m_, _ in dl if T.short(m_) not in PL and T.short(m_) != T.short(t["name"])])
        rec["attempts"].append(dict(n=att + 1, ok=not why, why="; ".join(why)[:1500], use=usum(us)))
        log(f"REPLAY attempt {att + 1}: {'PROVED (strict audit ok)' if not why else 'failed: ' + '; '.join(why)[:200]} (${usum(rec['use'])['cost']:.2f})")
        if not why: break
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{src[-12000:]}\n```\nLean reported:\n" + "\n".join(why)[:3000] + "\nFix it.")
    rec["tot"] = usum(rec["use"]); W("replay.jsonl", rec); log(f"REPLAY DONE ok={rec['ok']} {rec['tot']}"); sys.exit()


# ---------------------------------------------------------------- report
if MODE == "report":
    D = OUT
    print("== Step 0")
    for y in jl(f"{OUT}/step0.jsonl"):
        print(f"t{y['tid']} {y['piece']} (split in round {y['split_round']}; facts {len(y['facts'])}): " +
              (f"PROVED at attempt {y['attempts']}, strict {y.get('strict_ok')} {y.get('strict_why') or ''}" if y["ok"] else f"failed {y['attempts']} attempts") +
              f" | {y['tot']['tot'] // 1000}k tokens, {y['tot']['out'] // 1000}k out, ${y['tot']['cost']:.2f}" + (" INFRA" if y.get("infra") else "") + (" BUDGET" if y.get("budget") else ""))
    print("\n== Step 1 (self-coach on t28)")
    for rep in (1, 2, 3):
        D = f"{OUT}/rep{rep}"
        if not os.path.exists(D): continue
        C = jl(f"{D}/coach.jsonl"); Rs = jl(f"{D}/res.jsonl"); S_ = jl(f"{D}/solved.jsonl"); A_ = jl(f"{D}/audit.jsonl"); st = jl(f"{D}/status.jsonl")
        cu = usum([u for c in C for u in c.get("calls", [])]); pu = usum([u for r in Rs for u in r.get("use", [])]); al = usum([u for c in C for u in c.get("calls", [])] + [u for r in Rs for u in r.get("use", [])])
        sol = [y for y in S_ if y["solved"]]
        print(f"rep{rep}: rounds run {max([y['round'] for y in S_] + [-1])}; solved {('round %d via %s %s' % (sol[0]['round'], sol[0]['via'], sol[0]['sources'])) if sol else 'no'}; "
              f"audit {[a['ok'] for a in A_]}; status {st[-1] if st else 'running'}")
        print(f"   Opus: total {al['tot'] // 1000}k tokens ({al['out'] // 1000}k out, ${al['cost']:.2f}, {al['calls']} calls) = coach {cu['tot'] // 1000}k (${cu['cost']:.2f}) + practice {pu['tot'] // 1000}k (${pu['cost']:.2f}); "
              f"with the ladder estimate {(al['tot'] + LADDER['ctx'] + LADDER['out']) // 1000}k (${al['cost'] + LADDER['cost']:.2f}); "
              f"protocol {PROTOCOL_T28['tot'] // 1000}k (${PROTOCOL_T28['cost']}), coach only {PROTOCOL_T28['coach_tot'] // 1000}k")
        for c in C: print(f"   coach r{c['round']} items {[i.replace('star_sqrtNegDInE', '') for i in c['items']]}: " + ", ".join(f"{n.replace('star_sqrtNegDInE', '')}={v['kind']}" for n, v in c["results"].items()) + (f" ROUTE={c['route']['kind']}" if c.get("route") else ""))
        for R in sorted({r["round"] for r in Rs}): print(f"   practice r{R}: " + ", ".join(f"{r['item'].replace('star_sqrtNegDInE', '')} {r['npass']}/{r['n']}" for r in Rs if r["round"] == R))
        tr = tree(); tt = tr.get("28", {})
        for n, v in (tt.get("nodes") or {}).items(): print(f"   node r{v['round']} d{v['depth']} {n.replace('star_sqrtNegDInE', '')}: {nz(v['stmt'])[:220]}")
    print("\n== Step 2 (replay)")
    for y in jl(f"{OUT}/replay.jsonl"):
        print(f"ok={y['ok']} attempts={len(y['attempts'])} {y['tot']['tot'] // 1000}k tokens ({y['tot']['out'] // 1000}k out, ${y['tot']['cost']:.2f}) used_plan={y.get('used_plan')} extra={y.get('extra')}")
        for a in y["attempts"]: print(f"   attempt {a['n']}: {'ok' if a['ok'] else a['why'][:300]}")
    print(f"\nTrack C ledger total: ${ledger_spent('hunt_C'):.2f}")
    sys.exit()
