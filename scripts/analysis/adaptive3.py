"""Adaptive practice protocol v3: PRE-REGISTERED in docs/self_extension/PREREG_ADAPT3.md (30 Dec 2026). Read that first.
Test set: ONLY the 38 theorems Opus failed in 8 attempts with Lean feedback (runs/bp/adapt2/main/definitive38.json); the fixed-plan
pipeline never solved them either. v3 continues v2's plan trees (rounds 1-4 = v2) for rounds 5-8, with four changes:
  (1) RE-ROUTE: besides proving (a) or splitting (b) a blocking piece, the coach may write one new proof of the THEOREM per round that
      avoids stuck pieces, from proved pieces and <= 4 new lemmas. The theorem is proved if its ladder OR any route resolves.
  (2) dependency fix: a use of a piece written with its namespace (`Ns.name`) counts as a use (v2 missed these and lost solves).
  (3) both provers see the same facts (pieces proved by either), so the specialist-vs-general comparison differs only in weights.
  (4) every coach answer is saved (answers/).
Arms: the PROTOCOL (U: pieces from either prover), with two provers on identical items and prompts: P (bpc3) and S (per-theorem
specialist, a fresh LoRA from bpc3 every round on that theorem's prover proofs). Controls on every protocol solve: strict audit,
Opus alone with at least the protocol's Opus dollars on that theorem (omatch), bar B (barb).
Modes (NAME = runs/bp/adapt3/NAME):
  init | coach --round R | practice --round R --arm P|S --models S@PORT,.. [--spec-ports ..] [--shard i/k]
  | solve --round R --arm P|S|U | data --round R | audit | omatch | barb | report"""
import collections, concurrent.futures as cf, hashlib, itertools, json, math, os, re, shutil, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
NAME, MODE = sys.argv[1], sys.argv[2]
D = os.path.join(B.ROOT, "runs/bp/adapt3", NAME); os.makedirs(f"{D}/data", exist_ok=True)
V2 = os.path.join(B.ROOT, "runs/bp/adapt2/main")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
N, MAXIT, MAXW, CH = B.arg("--n", 32), 10, 3, 16
R = B.arg("--round", 0); lock = threading.Lock(); RUNS = {}
THM = "@thm"                                    # key of the theorem itself in a resolution map
PENDING = {}                                    # tid -> {piece: missing pieces} for pieces that HAVE a prover/pre proof waiting on earlier pieces
TEACH = dict(out=13735, ctx=20862, cost=0.328)   # mean Opus usage per ladder call (ledger, 389 calls): counted for the protocol
TEACH2 = dict(out=6014, ctx=22409, cost=0.187)   # mean Opus usage per sub-ladder call (ledger, 404 calls)
OMATCH_MAX = 24                                 # safety cap on omatch's extra Opus-alone attempts (a solve without a match is reported as unmatched)


def W(name, rec):
    with lock, open(f"{D}/{name}", "a") as f: f.write(json.dumps(rec) + "\n")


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


def targets():
    T_ = json.load(open(f"{D}/targets.json")); only = B.arg("--only", "")
    return [x for x in T_ if str(x["tid"]) in only.split(",")] if only else T_
PRE = json.load(open(f"{D}/pre.json")) if os.path.exists(f"{D}/pre.json") else {}
def tree(): return json.load(open(f"{D}/tree.json")) if os.path.exists(f"{D}/tree.json") else {}
def save_tree(tr):
    with lock:
        json.dump(tr, open(f"{D}/tree.json.tmp", "w")); os.replace(f"{D}/tree.json.tmp", f"{D}/tree.json")
def ttree(tr, tid): return tr.setdefault(str(tid), {"order": {}, "nodes": {}, "asm": {}, "routes": []})
def uses(name, proof): return re.search(r"(?<![\w'])" + re.escape(name) + r"(?![\w'])", proof) is not None


# ---------------------------------------------------------------- init: the 38 theorems, with v2's state (rounds 1-4)
if MODE == "init":
    keep = {x["tid"] for x in json.load(open(f"{V2}/definitive38.json"))}
    O2 = {y["tid"]: y for y in jl(f"{V2}/opusalone.jsonl")}
    assert len(keep) == 38 and all(not O2[t]["ok"] and not O2[t].get("infra") and O2[t]["rounds"] == 4 for t in keep)
    assert not os.path.exists(f"{D}/tree.json"), "already initialised"
    if NAME == "main":      # v2's protocol state is final once its round-4 coach and P/S practice are done (v2's fixed-plan arm F is not used here)
        lg = lambda a: open(f"{V2}/logs/practice_{a}_4.log").read().count(f"PRACTICE DONE {a} 4")
        assert lg("P") >= 2 and lg("S") >= 2, "v2's round-4 P/S practice has not finished"
    json.dump([x for x in json.load(open(f"{V2}/targets.json")) if x["tid"] in keep], open(f"{D}/targets.json", "w"), indent=1)
    shutil.copy(f"{V2}/pre.json", f"{D}/pre.json")
    for f in ("res.jsonl", "coach.jsonl", "solved.jsonl", "opusalone.jsonl", "audit.jsonl", "barb.jsonl"):
        with open(f"{D}/{f}", "w") as out:
            for y in jl(f"{V2}/{f}"):
                if y["tid"] in keep: y["v2"] = True; out.write(json.dumps(y) + "\n")
    tr = json.load(open(f"{V2}/tree.json")); tr = {k: v for k, v in tr.items() if int(k) in keep}
    nfix = 0
    for tid_, v in tr.items():
        v.setdefault("routes", []); steps = next(x["steps"] for x in json.load(open(f"{D}/targets.json")) if str(x["tid"]) == tid_)
        for n, ents in v["asm"].items():
            g = n if n in steps else v["nodes"][n]["step"]; lst = v["order"].get(g, [])
            earlier = (lst if n == g else lst[:lst.index(n)]) + steps[:steps.index(g)]
            for a in ents:
                d = [m for m in earlier if uses(m, a["proof"])]
                if d != a["deps"]: a["deps_v2"] = a["deps"]; a["deps"] = d; nfix += 1
    save_tree(tr); print(f"init: {len(keep)} theorems with v2's trees and records (rounds 1-4); {nfix} stored proofs got corrected dependencies"); sys.exit()


# ---------------------------------------------------------------- proofs, resolution, contexts
def stmt_of(x, tr, n):
    for s, st in tinfo(x)[3]["steps"]:
        if s == n: return st
    return ttree(tr, x["tid"])["nodes"][n]["stmt"]


def all_nodes(x, tr):
    """every piece in file order: each ladder step preceded by its pieces; then each route's lemmas (children before parents)."""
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
    """name -> (source, proof, deps) for every proved piece (prover / pre-existing / Opus's own proof / an assembly whose pieces are
    all proved), plus THM -> ("ladder" | route id, proof, deps) when the theorem itself resolves. bad: options that failed in a
    whole-file check, as (name, proof) or (THM, "ladder" | route id)."""
    tid = x["tid"]; tt = ttree(tr, tid); pre = PRE.get(str(tid), {}); RS = {}; seen = []; pend = PENDING[tid] = {}
    for n in all_nodes(x, tr):
        dd = lambda p: [m for m in seen if uses(m, p)]    # a prover proof can only name pieces that come before it in the file
        opts = [("prover", p, dd(p)) for p in PP.get((tid, n), [])] + [("pre", p, dd(p)) for p in pre.get(n, [])]
        opts += [("opus" if not a["deps"] else "asm", a["proof"], a["deps"]) for a in reversed(tt["asm"].get(n, []))]
        for src, p, deps in opts:
            if (n, p) not in bad and all(d in RS for d in deps): RS[n] = (src, p, deps); break
        if n not in RS:
            miss = [[d for d in deps if d not in RS] for src, p, deps in opts if src in ("prover", "pre") and (n, p) not in bad]
            if miss: pend[n] = min(miss, key=len)
        seen.append(n)
    if all(s in RS for s in x["steps"]) and (THM, "ladder") not in bad: RS[THM] = ("ladder", None, list(x["steps"]))
    else:
        for rt in reversed(tt["routes"]):
            if (THM, rt["id"]) not in bad and all(d in RS for d in rt["deps"]): RS[THM] = (rt["id"], rt["proof"], rt["deps"]); break
    return RS


def node_ctx(x, tr, n, allowed=None):
    """(lib, context) for piece n. Ladder-step pieces: the file prefix, the earlier ladder steps as facts, the pieces before n in its
    step's list. Route lemmas: the file prefix, the ladder steps, the route's lemmas before n. `allowed`: only these pieces as facts
    (for a route lemma this also filters the ladder steps)."""
    lib, tp, t, r = tinfo(x); names = [s for s, _ in r["steps"]]; tt = ttree(tr, x["tid"])
    g = n if n in names else tt["nodes"][n]["step"]; lst = tt["order"].get(g, [])
    pre = lst if n == g else lst[:lst.index(n)]; pre = [m for m in pre if allowed is None or m in allowed]
    facts = r["steps"][:names.index(g)] if g in names else [(s, st) for s, st in r["steps"] if allowed is None or s in allowed]
    ctx = tp + ("\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in facts) if facts else "")
    ctx += ("\n\n" + "\n\n".join(tt["nodes"][m]["stmt"] + " := by\n  sorry" for m in pre) if pre else "")
    return lib, ctx


def last_bad(tid):
    """(name, proof) / (THM, option) pairs that failed the latest whole-file check of the protocol (U) on this theorem."""
    ys = [y for y in jl(f"{D}/solved.jsonl") if y["arm"] == "U" and y["tid"] == tid and not y.get("infra")]
    return frozenset(tuple(b) for b in (max(ys, key=lambda y: y["round"]).get("bad") or [])) if ys else frozenset()


def solved(arm, upto): return {y["tid"] for y in jl(f"{D}/solved.jsonl") if y["arm"] == arm and y["round"] <= upto and y["solved"]}
def solved_protocol(upto): return solved("U", upto) | solved("P", upto) | solved("S", upto)
ARMS_PP = {"P": ("P",), "S": ("S",), "U": ("P", "S")}


def blocking(x, tr, RS, cap):
    """the deepest unproved pieces that block the theorem: round-robin over the newest route, the ladder, then older routes."""
    tt = ttree(tr, x["tid"])
    if THM in RS: return []
    pend = PENDING.get(x["tid"], {})
    def deepest(n, seen):
        if n in seen: return []
        seen.add(n)
        if n in pend: return [m for d in pend[n] for m in deepest(d, seen)]      # it has a proof; what it waits on is the blocker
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


# ---------------------------------------------------------------- coach (Opus)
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
    tid = x["tid"]; recs = [y for y in jl(f"{D}/res.jsonl") if y["tid"] == tid and y["item"] == n and y["arm"] in ("P", "S")]
    tries = sum(y["n"] for y in recs) + x.get("tries", {}).get(n, 0); ok = sum(y["npass"] for y in recs)
    out = [f"Exploration for `{n}`: {ok}/{tries} prover attempts passed so far."]
    fs = [f for y in recs for f in y.get("fails", [])][-2:]
    for p, e in fs: out.append(f"A failed prover attempt:\n```lean4\n{p[:1500]}\n```\nLean: {e[:600]}")
    if not fs and x.get("errs", {}).get(n): out.append("Lean's errors on earlier prover attempts: " + " | ".join(e[:400] for e in x["errs"][n]))
    tt = ttree(tr, tid); g = n if n in x["steps"] else tt["nodes"][n]["step"]
    near = [m for m in tt["order"].get(g, []) + [g] if m in RS and RS[m][0] == "prover" and m != n][-4:]
    for m in near: out.append(f"The prover proved `{m}` with:\n```lean4\n{RS[m][1].strip()[:600]}\n```")
    return "\n".join(out)


def compile_new(head, lem, final_stmt, proof):
    """compile head + new lemmas (sorry) + final_stmt := proof. -> (lemmas kept, error or ''); drops lemmas that do not compile once."""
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
    """-> (kind, proof, new lemmas, deps, error) for (a) / (b) on piece n: compiles ctx (every earlier piece as a fact) + lemmas + n := proof."""
    lem, proof = parse_block(block, n, prefix)
    if proof is None: return None, None, [], [], "no proof of the item in the block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, None, [], [], "banned keyword in the item's proof"
    lib, ctx = node_ctx(x, tr, n); lem, err = compile_new(ctx + "\n\n", lem, stmt_of(x, tr, n), proof)
    if err: return None, None, [], [], err
    tt = ttree(tr, x["tid"]); g = n if n in x["steps"] else tt["nodes"][n]["step"]; lst = tt["order"].get(g, [])
    earlier = lst if n == g else lst[:lst.index(n)]
    if g not in x["steps"]: earlier = list(x["steps"]) + earlier          # route lemmas see every ladder step
    else: earlier = earlier + list(x["steps"][:x["steps"].index(g)])
    deps = [m for m in earlier + [l["name"] for l in lem] if uses(m, proof)]
    return ("split" if lem else "prove"), proof, lem, deps, ""


def check_route(x, tr, block, Rr):
    """-> (route dict, error): compiles prefix + every ladder step and every piece of the tree as facts + route lemmas + the theorem."""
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


if MODE == "coach":
    tr = tree(); TG = targets()
    done = {y["tid"] for y in jl(f"{D}/coach.jsonl") if y["round"] == R and (not y.get("infra") or any(v["kind"] not in ("failed", "skip") for v in y["results"].values()) or (y.get("route") or {}).get("kind") == "route")}
    PPu = prover_proofs(("P", "S"), R - 1); sol = solved_protocol(R - 1); os.makedirs(f"{D}/prompts", exist_ok=True); os.makedirs(f"{D}/answers", exist_ok=True)
    def one(x):
        tid = x["tid"]; thm = T.short(tinfo(x)[2]["name"])
        if tid in done or tid in sol: return
        with lock: RS = resolve(x, tr, PPu, bad=last_bad(tid)); items = blocking(x, tr, RS, MAXW)
        if not items: return
        head = COACH.replace("{n}", str(N)).replace("{R}", str(R)).replace("{thm}", thm)
        plan = plan_code(x, tr, RS); expl = {n: exploration(x, tr, n, RS) for n in items}
        json.dump(dict(head=head, plan=plan, expl=expl), open(f"{D}/prompts/c{R}_{tid}.json", "w"))
        prompt = head + "\n\n```lean4\n" + plan + "\n```\n\nWORK ITEMS:\n" + "\n\n".join(f"{k + 1}. `{n}`\n" + expl[n] for k, n in enumerate(items))
        rec = dict(tid=tid, round=R, items=items, use=[], results={}); todo = list(items) + ["@ROUTE"]; hist = ""; answers = []
        for call in range(2):
            B._ouse.all = []; o = B.opus(prompt + hist); answers.append(o or "")
            rec["use"].append(dict(ctx=sum(u["ctx"] for u in B._ouse.all), out=sum(u["out"] for u in B._ouse.all), cost=round(sum(u["cost"] for u in B._ouse.all), 4), billed=len(B._ouse.all)))
            secs = {}
            for m in re.finditer(r"###\s*(?:ITEM\s+(\S+)|(ROUTE))[^\n]*\n(.*?)(?=###\s*(?:ITEM|ROUTE)|\Z)", o or "", re.S):
                secs["@ROUTE" if m.group(2) else m.group(1).strip("` ")] = m.group(3)
            errs = {}
            for n in todo:
                sec = secs.get("@ROUTE") if n == "@ROUTE" else next((v for k_, v in secs.items() if k_ != "@ROUTE" and T.short(k_) == T.short(n)), None)
                if n == "@ROUTE" and sec is None: continue                      # no route proposed: fine
                if n != "@ROUTE" and sec is not None and sec.strip().upper().startswith("SKIP"): rec["results"][n] = dict(kind="skip"); continue
                cbs = re.findall(r"```lean4?\n(.*?)```", sec or "", re.S)
                if not cbs: errs[n] = "no ```lean4 block under `### " + ("ROUTE" if n == "@ROUTE" else "ITEM " + n) + "`"; continue
                if n == "@ROUTE":
                    rt, err = check_route(x, tr, cbs[-1], R)
                    if err.startswith("INFRA"): rec["infra"] = True; break
                    if err: errs[n] = err; continue
                    with lock:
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
                with lock:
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
        open(f"{D}/answers/c{R}_{tid}.txt", "a").write("\n\n======== REPAIR CALL ========\n\n".join(answers))
        W("coach.jsonl", rec)
        print(f"coach r{R} t{tid} {x['name'][:40]}: " + ", ".join(f"{n[-24:]}={v['kind']}" for n, v in rec["results"].items()) +
              (f", ROUTE={rec['route']['kind']}" if rec.get("route") else "") + (" INFRA" if rec.get("infra") else ""), flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 10)) as ex: list(ex.map(one, TG))
    print("COACH DONE", R, flush=True); sys.exit()


# ---------------------------------------------------------------- practice (P and S: identical items and prompts)
def items_for(x, tr, upto):
    tid = x["tid"]
    if tid in solved_protocol(upto): return []
    RS = resolve(x, tr, prover_proofs(("P", "S"), upto), bad=last_bad(tid)); tt = ttree(tr, tid)
    if THM in RS: return []
    blk = set(blocking(x, tr, RS, 99)); cand = [n for n in all_nodes(x, tr) if n not in RS and n not in PENDING.get(tid, {})]
    key = lambda n: (n not in blk, -(tt["nodes"][n]["depth"] if n in tt["nodes"] else 0), -(tt["nodes"][n]["round"] if n in tt["nodes"] else 0))
    return sorted(cand, key=key)[:MAXIT]


if MODE == "practice":
    arm = B.arg("--arm", "P"); assert arm in ("P", "S"); tr = tree(); TG = targets()
    if B.arg("--shard", ""):
        si, sn = B.arg("--shard", "").split("/"); TG = [x for x in TG if x["tid"] % int(sn) == int(si)]
    servers = []
    for m in B.arg("--models", "").split(","):
        served, port = m.split("@"); B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=served); servers.append(m)
    spec = {}                                   # S: tid -> ARMS keys serving that theorem's specialist S{tid}_{R-1}
    if arm == "S":
        ports = B.arg("--spec-ports", "8340,8341,8342,8343").split(","); import urllib.request
        have = set()
        for p in ports:
            try: have |= {m["id"] for m in json.load(urllib.request.urlopen(f"http://localhost:{p}/v1/models", timeout=20))["data"]}
            except Exception as e: print("ABORT: specialist server", p, e, flush=True); sys.exit(2)
        for x in TG:
            nm = f"S{x['tid']}_{R - 1}"; mdl = nm if nm in have else "bpc3"; spec[x["tid"]] = []
            if mdl == "bpc3": print(f"NOTE: no specialist {nm}; t{x['tid']} uses bpc3", flush=True)
            for p in ports:
                k = f"{mdl}@{p}"; B.ARMS[k] = dict(url=f"http://localhost:{p}/v1", model=mdl); spec[x["tid"]].append(k)
    for sv in servers:
        if not T.served(sv): print(f"ABORT: {sv} not served", flush=True); sys.exit(2)
    rr = itertools.cycle(servers); rrl = threading.Lock(); rrs = collections.defaultdict(itertools.count)
    doneR = {(y["tid"], y["item"]) for y in jl(f"{D}/res.jsonl") if y["arm"] == arm and y["round"] == R}
    allowedRS = {x["tid"]: resolve(x, tr, prover_proofs(("P", "S"), R - 1), bad=last_bad(x["tid"])) for x in TG}      # the SAME facts for both provers

    def one(job):
        x, item = job; tid = x["tid"]
        if (tid, item) in doneR: return
        t0 = time.time()
        try:
            st = stmt_of(x, tr, item); lib, ctx = node_ctx(x, tr, item, set(allowedRS[tid])); prompt = T.step_prompt(lib, ctx, item, st)
            jobs = [CH] * (N // CH)
            def go(kk):
                if arm == "S":
                    ks = spec[tid]; sv = ks[next(rrs[tid]) % len(ks)]
                else:
                    with rrl: sv = next(rr)
                B._puse.last = None; o = B.prover(sv, prompt, kk); return o, (B._puse.last or {}).get("gen", 0)
            outs = []; gen = 0
            with cf.ThreadPoolExecutor(len(jobs)) as ex:
                for o, g_ in ex.map(go, jobs): outs += o; gen += g_
            outs = [o for o in outs if o.strip()]
            if len(outs) < N // 2: raise RuntimeError(f"INFRA: only {len(outs)} of {N} prover outputs")
            cands = [B.extract(o, item) for o in outs]
            uniq = list(dict.fromkeys((p or "").strip() for p in cands)); chunks = [uniq[i:i + CH] for i in range(0, len(uniq), CH)]
            with cf.ThreadPoolExecutor(max(1, len(chunks))) as ex:
                res = list(ex.map(lambda ch: B.check(dict(name=item, stmt=st), ctx, [p or None for p in ch]), chunks))
            if any(w.startswith("INFRA") for r_ in res for _, w in r_): raise RuntimeError("INFRA: " + next(w for r_ in res for _, w in r_ if w.startswith("INFRA"))[:150])
            U = dict(zip(uniq, (v for r_ in res for v in r_))); flat = [U[(p or "").strip()] for p in cands]
            good = sorted({cands[j].strip() for j, (ok, _) in enumerate(flat) if ok}, key=len)
            npass = sum(bool(ok or w == "not confirmed (enough passes)") for ok, w in flat)
            fails = [(cands[j] or "", w[:600]) for j, (ok, w) in enumerate(flat) if not ok and cands[j]][:2]
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=len(cands), npass=npass, proofs=good[:3], fails=fails, gen_tokens=gen,
                       model=(spec[tid][0].split("@")[0] if arm == "S" else "bpc3"), secs=round(time.time() - t0))
        except Exception as e:
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=0, npass=0, proofs=[], fails=[], infra=True, why=str(e)[:200])
        W("infra.jsonl" if rec.get("infra") else "res.jsonl", rec)
        print(f"{arm} r{R} t{tid} {item[-44:]}: {rec['npass']}/{rec['n']}" + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""), flush=True)

    jobs = [(x, it) for x in TG for it in items_for(x, tr, R - 1)]
    print(f"practice {arm} r{R}: {len(jobs)} items over {len(TG)} theorems", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs))
    print("PRACTICE DONE", arm, R, flush=True); sys.exit()


# ---------------------------------------------------------------- solve (the whole theorem compiles from resolved pieces)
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


def try_solve(arm, x, tr, upto):
    PP = prover_proofs(ARMS_PP[arm], upto); bad = set()
    for it in range(8):
        RS = resolve(x, tr, PP, bad=frozenset(bad))
        if THM not in RS: return dict(solved=False, left=[s for s in x["steps"] if s not in RS], bad=sorted(map(list, bad), key=str))
        head, src, ranges, a0 = build_src(x, tr, RS)
        rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
        if o == "error: timeout" or o.startswith("error: ssh"): return dict(solved=False, infra=True)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        if rc == 0 and not errs and not sor and not o.startswith("error:"):
            return dict(solved=True, via=RS[THM][0], src=src[len(head) - 1:], sources=dict(collections.Counter(RS[n][0] for n, _, _, _ in ranges)))
        badn = [(n, p) for n, p, a, b in ranges if any(a <= l_ <= b for l_, _ in errs) or any(a <= int(m.group(1)) <= b for m in sor)]
        if badn: bad |= set(badn)
        elif errs or sor: bad.add((THM, RS[THM][0]))                     # the theorem's own proof (ladder assembly or route) fails
        else: return dict(solved=False, why=o[-200:], bad=sorted(map(list, bad), key=str))
    return dict(solved=False, why="gave up after 8 repairs", bad=sorted(map(list, bad), key=str))


if MODE == "solve":
    arm = B.arg("--arm", "U"); tr = tree(); prev = solved(arm, R - 1)
    doneR = {y["tid"] for y in jl(f"{D}/solved.jsonl") if y["arm"] == arm and y["round"] == R and not y.get("infra")}
    def one(x):
        if x["tid"] in prev or x["tid"] in doneR: return
        r = try_solve(arm, x, tr, R); W("solved.jsonl", dict(arm=arm, round=R, tid=x["tid"], **r))
        if r["solved"]: print(f"SOLVED {arm} r{R} t{x['tid']} {x['name']} via {r['via']} sources {r['sources']}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, targets()))
    print(f"solve {arm} r{R}: {len(solved(arm, R))} theorems solved so far", flush=True); sys.exit()


# ---------------------------------------------------------------- specialist training data (one file per theorem the protocol has not solved)
if MODE == "data":
    tr = tree(); PPu = prover_proofs(("P", "S"), R); done = solved_protocol(R); files = []
    for x in targets():
        tid = x["tid"]
        if tid in done: continue
        RSu = resolve(x, tr, PPu, bad=last_bad(tid)); lib, tp, t, r = tinfo(x); out = []
        for n in all_nodes(x, tr):
            ps = PPu.get((tid, n), []) + (PRE.get(str(tid), {}).get(n, []) if n in x["steps"] else [])
            if not ps: continue
            st = stmt_of(x, tr, n); _, ctx = node_ctx(x, tr, n, set(RSu))
            prompt = T.step_prompt(lib, ctx, n, st)
            for p in list(dict.fromkeys(ps))[:3]: out.append(dict(prompt=prompt, response="```lean4\n" + st + " :=" + p.rstrip() + "\n```"))
        if not out: continue
        fid = f"S{tid}_{R}"; files.append(fid)
        with open(f"{D}/data/{fid}.jsonl", "w") as f:
            for d_ in out: f.write(json.dumps(d_) + "\n")
    open(f"{D}/data/files_{R}.txt", "w").write(",".join(files))
    print(f"data r{R}: {len(files)} specialist files", flush=True); sys.exit()


# ---------------------------------------------------------------- strict audit of every solve
def decls_of(src):
    ds = [B.split_decl(b) for b in B.blocks(src.strip("\n")) if B.split_decl(b)]
    return [(re.search(r"(?:theorem|lemma)\s+(\S+)", d[0]).group(1), d) for d in ds]
nz = lambda q: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", q, flags=re.S)).strip()


def real_head(x):
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
    return (real[:m.start()] if m else real) + "\n\n"


def compile_check(head, src, names):
    STD = {"propext", "Classical.choice", "Quot.sound"}; why = []
    rc, o = B.lean(head + src.strip("\n") + "\n\n" + "".join(f"#print axioms {n_}\n" for n_ in names))
    first = head.count("\n") + 1
    if o.startswith("error:"): return ["INFRA " + o[:100]]
    errs = [e.group(0) for e in re.finditer(r":(\d+):\d+: error[^\n]*", o) if int(e.group(1)) >= first]
    sor = [q for q in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(q.group(1)) >= first]
    if errs: why.append("compile: " + errs[0][:200])
    if sor: why.append(f"{len(sor)} sorry warnings")
    ax = {}
    for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", o):
        for m_ in names:
            if n_ == m_ or n_.endswith("." + m_): ax[m_] = {a.strip() for a in a_.split(",") if a.strip()}
    for n_ in names:
        if n_ not in ax: why.append(f"no axioms output for {n_}")
        elif ax[n_] - STD: why.append(f"{n_}: axioms {sorted(ax[n_] - STD)}")
    return why


if MODE == "audit":
    tr = tree(); TG = {x["tid"]: x for x in targets()}; done = {(y["arm"], y["tid"]) for y in jl(f"{D}/audit.jsonl") if not y.get("infra")}
    jobs = {}
    for y in jl(f"{D}/solved.jsonl"):
        if y["solved"] and y["tid"] in TG and (y["arm"], y["tid"]) not in done: jobs.setdefault((y["arm"], y["tid"]), y)
    def one(y):
        x = TG[y["tid"]]; lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); L = dict(r["steps"]); why = []
        dl = decls_of(y["src"]); names = [n_ for n_, _ in dl]
        if T.short(names[-1]) != T.short(t["name"]) or nz(dl[-1][1][0] + dl[-1][1][1]) != nz(t["stmt"]): why.append("theorem statement differs")
        for n_, d in dl[:-1]:
            want = L.get(n_) or tt["nodes"].get(n_, {}).get("stmt")
            if want is None: why.append(f"unknown declaration {n_}")
            elif nz(d[0] + d[1]) != nz(want): why.append(f"{n_} statement differs")
        if y.get("via", "ladder") == "ladder" and [s_ for s_ in x["steps"] if s_ not in names]: why.append("ladder steps missing")
        if B.S.BANNED.search(B.S.strip_comments(y["src"])): why.append("banned token")
        why += compile_check(real_head(x), y["src"], names)
        rec = dict(arm=y["arm"], tid=y["tid"], round=y["round"], via=y.get("via", "ladder"), ok=not why, why=why)
        if any(w.startswith("INFRA") for w in why): rec["infra"] = True
        W("audit.jsonl", rec); print("AUDIT", y["arm"], y["tid"], x["name"], "ok" if not why else "FAIL " + "; ".join(why)[:300], flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs.values()))
    sys.exit()


# ---------------------------------------------------------------- matched-dollar Opus alone on every protocol solve
def tot(u): return u["ctx"] + u["out"]           # total Opus tokens of a call: context read (incl. cached) + output


def protocol_use(x, Cc):
    """every Opus token (and dollar) spent on this theorem for the protocol: coach calls (v2 + v3), its ladder and the earlier
    pipeline's sub-ladders (per-call ledger means, since those calls were not logged per theorem)."""
    rd = os.path.join(B.ROOT, "runs/bp", x["run"])
    nt = sum(y.get("calls", 1) for y in jl(f"{rd}/teach.jsonl") if y["key"] == x["key"])
    nt2 = sum(y.get("calls", 1) for y in jl(f"{rd}/teach2.jsonl") if y["key"] == x["key"])
    us = [u for c in Cc if c["tid"] == x["tid"] for u in c["use"] if u]
    agg = {k: sum(u[k] for u in us) + nt * TEACH[k] + nt2 * TEACH2[k] for k in ("out", "ctx", "cost")}
    agg["tot"] = agg["out"] + agg["ctx"]
    return agg, dict(coach_out=sum(u["out"] for u in us), coach_ctx=sum(u["ctx"] for u in us), coach_usd=round(sum(u["cost"] for u in us), 2), ladder_calls=nt, subladder_calls=nt2)


if MODE == "omatch":
    """Equal-Opus-tokens control (the definition of beyond Opus; see PREREG_ADAPT3.md). Opus alone (the O procedure: fresh sessions of
    4 attempts with Lean's feedback, seeing BOTH lemma lists) continues on each theorem the protocol solved until it has used at least
    the protocol's Opus usage on that theorem in total tokens, output tokens AND dollars (so any of the three definitions can be read
    off afterwards from the per-attempt log). Usage before = v2's measured attempts 5-8 only (attempts 1-4 were not logged per
    theorem, which can only give Opus alone more). Safety cap OMATCH_MAX attempts; a definition not reached is reported UNMATCHED."""
    TG = {x["tid"]: x for x in targets()}; Cc = jl(f"{D}/coach.jsonl"); O0 = {y["tid"]: y for y in jl(f"{D}/opusalone.jsonl")}
    done = {y["tid"] for y in jl(f"{D}/omatch.jsonl") if not y.get("infra")}
    todo = sorted({y["tid"] for y in jl(f"{D}/solved.jsonl") if y["solved"]} - done)
    def one(tid):
        x = TG[tid]; need, parts = protocol_use(x, Cc); u0 = [u for u in (O0[tid].get("use") or []) if u]
        have = dict(out=sum(u["out"] for u in u0), tot=sum(tot(u) for u in u0), cost=sum(u["cost"] for u in u0))
        Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; prefix, lib = B.context(t, Dd["tasks"], Dd["order"])
        lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n" + lib
        rec = dict(tid=tid, protocol=dict(out=need["out"], tot=need["tot"], cost=round(need["cost"], 2)), protocol_parts=parts,
                   o_before=dict(have, cost=round(have["cost"], 2)), attempts=[], ok=False, use=[]); att = 0
        reached = lambda: have["tot"] >= need["tot"] and have["out"] >= need["out"] and have["cost"] >= need["cost"]
        while not reached() and att < OMATCH_MAX:
            B._ouse.all = []; m = B.opus_task(t, prefix, lib, 4); allu = list(B._ouse.all); per = [u for u in (m.get("use") or []) if u]
            extra = dict(out=sum(u["out"] for u in allu) - sum(u["out"] for u in per), tot=sum(tot(u) for u in allu) - sum(tot(u) for u in per),
                         cost=sum(u["cost"] for u in allu) - sum(u["cost"] for u in per))       # internal retries, booked on the last attempt
            for k_, u in enumerate(per):
                have["out"] += u["out"]; have["tot"] += tot(u); have["cost"] += u["cost"]
                if k_ == len(per) - 1: have = {k: have[k] + extra[k] for k in have}
                att += 1; last = k_ == len(per) - 1
                rec["attempts"].append(dict(n=att, ok=bool(m.get("ok")) and last, cum_out=have["out"], cum_tot=have["tot"], cum_usd=round(have["cost"], 3)))
            rec["use"] += allu
            if str(m.get("why", "")).startswith("INFRA"): rec["infra"] = True; break
            if m.get("ok"): rec["ok"] = True; rec["proof"] = m.get("proof"); break
        okat = next((a for a in rec["attempts"] if a["ok"]), None)
        # per definition: matched = Opus alone was given at least the protocol's budget, or succeeded within it;
        # beyond = it did not succeed within that budget
        for dfn, key, nk in (("tokens", "cum_tot", "tot"), ("output_tokens", "cum_out", "out"), ("dollars", "cum_usd", "cost")):
            within = okat is not None and okat[key] <= need[nk] + 1e-9
            rec[dfn] = dict(matched=have[nk] >= need[nk] or within, opus_solved_within=within)
        rec.update(o_total=dict(have, cost=round(have["cost"], 2)), new_attempts=att)
        W("omatch.jsonl", rec); print("OMATCH", tid, x["name"], {k: v for k, v in rec.items() if k not in ("use", "proof", "attempts")}, flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, todo))
    sys.exit()


# ---------------------------------------------------------------- set-level equal-token control on ALL 38 (PREREG_R38.md, 31 Dec)
if MODE == "rmatch":
    """PREREG_R38.md M1. Opus alone (the O procedure: fresh sessions of 4 attempts with Lean's feedback, BOTH lemma lists) on EVERY
    target, solved by the protocol or not, with a FRESH budget equal to the protocol's whole Opus usage on that theorem (v2 + v3 coach
    calls, its ladder, the earlier pipeline's sub-ladders; see protocol_use). Attempts 5-8 (the selection attempts) are NOT counted
    against it, which can only favour Opus alone. Stops at the first success, or once the budget is reached in total tokens (context
    read incl. cached + output, the agreed definition); output tokens and dollars are logged per attempt. Safety cap --max attempts."""
    RM = B.arg("--max", 40); TG = targets(); Cc = jl(f"{D}/coach.jsonl"); dry = "--dry" in sys.argv
    done = {y["tid"] for y in jl(f"{D}/rmatch.jsonl") if not y.get("infra")}
    def one(x):
        tid = x["tid"]; need, parts = protocol_use(x, Cc)
        if dry: print("BUDGET", tid, x["run"], x["name"][:40], {k: round(v, 2) for k, v in need.items()}, parts, flush=True); return need
        if tid in done: return need
        Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; prefix, lib = B.context(t, Dd["tasks"], Dd["order"])
        lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n" + lib
        have = dict(out=0, tot=0, cost=0.0); att = 0
        rec = dict(tid=tid, run=x["run"], name=x["name"], protocol=dict(out=need["out"], tot=need["tot"], cost=round(need["cost"], 2)),
                   protocol_parts=parts, attempts=[], ok=False, use=[])
        while have["tot"] < need["tot"] and att < RM:
            B._ouse.all = []; m = B.opus_task(t, prefix, lib, 4); allu = list(B._ouse.all); per = [u for u in (m.get("use") or []) if u]
            extra = dict(out=sum(u["out"] for u in allu) - sum(u["out"] for u in per), tot=sum(tot(u) for u in allu) - sum(tot(u) for u in per),
                         cost=sum(u["cost"] for u in allu) - sum(u["cost"] for u in per))
            for k_, u in enumerate(per):
                have["out"] += u["out"]; have["tot"] += tot(u); have["cost"] += u["cost"]
                if k_ == len(per) - 1: have = {k: have[k] + extra[k] for k in have}
                att += 1; last = k_ == len(per) - 1
                rec["attempts"].append(dict(n=att, ok=bool(m.get("ok")) and last, cum_out=have["out"], cum_tot=have["tot"], cum_usd=round(have["cost"], 3)))
            rec["use"] += allu
            if str(m.get("why", "")).startswith("INFRA"): rec["infra"] = True; break
            if m.get("ok"): rec["ok"] = True; rec["proof"] = m.get("proof"); break
        okat = next((a for a in rec["attempts"] if a["ok"]), None)
        rec["solved_within_tokens"] = okat is not None and okat["cum_tot"] <= need["tot"]
        rec["solved_within_dollars"] = okat is not None and okat["cum_usd"] <= need["cost"] + 1e-9
        rec.update(o_total=dict(have, cost=round(have["cost"], 2)), new_attempts=att, matched=have["tot"] >= need["tot"] or okat is not None)
        W("rmatch.jsonl", rec); print("RMATCH", tid, x["name"][:40], {k: v for k, v in rec.items() if k not in ("use", "proof", "attempts", "protocol_parts")}, flush=True)
        return need
    with cf.ThreadPoolExecutor(1 if dry else B.arg("--par", 8)) as ex: needs = list(ex.map(one, TG))
    if dry: print("TOTAL budget: tokens %.2fM, output %.2fM, $%.2f" % (sum(n["tot"] for n in needs) / 1e6, sum(n["out"] for n in needs) / 1e6, sum(n["cost"] for n in needs)))
    sys.exit()


# ---------------------------------------------------------------- bar B: Opus proves every prover-found piece of the winning tree
if MODE == "barb":
    tr = tree(); TG = {x["tid"]: x for x in targets()}; done = {y["tid"] for y in jl(f"{D}/barb.jsonl") if not y.get("infra")}
    win = {}
    for y in jl(f"{D}/solved.jsonl"):            # the first protocol solve of each theorem (U, then P, then S, in the same round)
        if y["solved"] and y["tid"] not in done:
            k = (y["round"], "UPS".index(y["arm"]) if y["arm"] in "UPS" else 9)
            if y["tid"] not in win or k < win[y["tid"]][0]: win[y["tid"]] = (k, y)
    def one(y):
        x = TG[y["tid"]]; tid = x["tid"]; lib, tp, t, r = tinfo(x); PP = prover_proofs(ARMS_PP.get(y["arm"], ("P", "S")), y["round"]); pre = PRE.get(str(tid), {})
        dl = decls_of(y["src"]); rec = dict(tid=tid, arm=y["arm"], round=y["round"], pieces=[], use=[])
        found = [n_ for n_, d in dl[:-1] if d[2].strip() in [p.strip() for p in PP.get((tid, T.short(n_)), []) + pre.get(T.short(n_), [])]]
        rec["n_prover_pieces"] = len(found); prf = {}
        inwin = {T.short(n_) for n_, _ in dl}           # Opus may use only pieces that are in the winning tree (as the prover did)
        for n_ in found:
            st = stmt_of(x, tr, T.short(n_)); _, ctx = node_ctx(x, tr, T.short(n_), inwin)
            m = B.opus_task(dict(name=T.short(n_), stmt=st), ctx, lib, 2); rec["use"] += m.get("use") or []
            rec["pieces"].append(dict(name=n_, ok=bool(m.get("ok")), rounds=m.get("rounds")))
            if str(m.get("why", "")).startswith("INFRA"): rec["infra"] = True; break
            if not m.get("ok"): break
            prf[n_] = m["proof"]
        rec["opus_pieces"] = f"{len(prf)}/{len(found)}"
        if len(prf) == len(found) and not rec.get("infra"):
            src = "\n\n".join(d[0] + d[1] + " :=" + (prf[n_] if n_ in prf else d[2]).rstrip() for n_, d in dl) + "\n"
            why = compile_check(real_head(x), src, [n_ for n_, _ in dl]); rec["barB"] = not why; rec["why"] = why[:3]   # real prefix, as the audit
        else: rec["barB"] = False
        W("barb.jsonl", rec); print("BARB", tid, x["name"], rec["opus_pieces"], "passes bar B (Opus does it with the plan)" if rec["barB"] else "Opus cannot redo the prover's pieces", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 3)) as ex: list(ex.map(one, [v for _, v in win.values()]))
    sys.exit()


# ---------------------------------------------------------------- report (pre-registered outcomes)
if MODE == "report":
    TG = targets(); NM = {x["tid"]: x["name"] for x in TG}; S_ = jl(f"{D}/solved.jsonl"); C = jl(f"{D}/coach.jsonl")
    rounds = sorted({c["round"] for c in C} | {y["round"] for y in S_}); last = rounds[-1]
    prot = {r_: solved_protocol(r_) for r_ in rounds}
    O0 = {y["tid"]: y for y in jl(f"{D}/opusalone.jsonl")}; OM = {y["tid"]: y for y in jl(f"{D}/omatch.jsonl") if not y.get("infra")}
    print(f"{len(TG)} theorems, every one failed by Opus alone in 8 attempts (v2 O arm: {sum(not y['ok'] for y in O0.values())}/{len(O0)} failed). Rounds {rounds} (1-4 = v2, 5+ = v3).\n")
    print("| round | protocol solves (cumulative) | P alone | S alone | coach $ (cumulative) | coach output tokens (cum.) | coach context tokens (cum.) |\n|---|---|---|---|---|---|---|")
    cu = lambda recs, k: sum(u[k] for c in recs for u in c["use"] if u)
    for r_ in rounds:
        cr = [c for c in C if c["round"] <= r_]
        print(f"| {r_} | {len(prot[r_])} | {len(solved('P', r_))} | {len(solved('S', r_))} | {cu(cr, 'cost'):.2f} | {cu(cr, 'out') // 1000}k | {cu(cr, 'ctx') // 1000}k |")
    oc = sum(u["cost"] for y in O0.values() for u in (y.get("use") or []) if u); oo = sum(u["out"] for y in O0.values() for u in (y.get("use") or []) if u)
    print(f"\nOpus alone, attempts 5-8 on these {len(O0)} theorems (0 solves by construction of the set): ${oc:.2f}, {oo // 1000}k output tokens.")
    print("\nProtocol solves:")
    for t in sorted(prot[last]):
        ys = [y for y in S_ if y["tid"] == t and y["solved"]]; y = min(ys, key=lambda y: (y["round"], "UPS".index(y["arm"]) if y["arm"] in "UPS" else 9))
        om = OM.get(t)
        print(f"  t{t} {NM[t]}: round {y['round']} ({y['arm']}), via {y.get('via', 'ladder')}, pieces by source {y.get('sources')}; "
              f"protocol coach ${sum(u['cost'] for c in C if c['tid'] == t for u in c['use'] if u):.2f}; "
              + (f"Opus alone {'SOLVED' if om['ok'] else 'failed'} after {om['new_attempts']} more attempts; Opus alone used {om['o_total']['tot'] // 1000}k tokens "
                 f"({om['o_total']['out'] // 1000}k output, ${om['o_total']['cost']:.2f}) vs protocol {om['protocol']['tot'] // 1000}k ({om['protocol']['out'] // 1000}k output, ${om['protocol']['cost']:.2f})" if om else "equal-token Opus alone: not run yet"))
    AUD = collections.defaultdict(list)
    for a in jl(f"{D}/audit.jsonl"):
        if not a.get("infra"): AUD[a["tid"]].append(a["ok"])
    aud_ok = {t for t, v in AUD.items() if any(v)}; BEY = {}
    for dfn, label in (("tokens", "EQUAL OPUS TOKENS (primary: context + output)"), ("output_tokens", "equal Opus output tokens"), ("dollars", "equal Opus dollars")):
        bey = sorted(t for t in prot[last] if t in OM and t in aud_ok and OM[t][dfn]["matched"] and not OM[t][dfn]["opus_solved_within"]); BEY[dfn] = bey
        print(f"\nBEYOND OPUS at {label}: {len(bey)} {[f't{t} {NM[t]}' for t in bey]}"
              f"; unmatched {[f't{t}' for t in prot[last] if t in OM and not OM[t][dfn]['matched']]}")
    print(f"  not yet decidable: unaudited {[f't{t}' for t in prot[last] if t not in aud_ok]}, control not run {[f't{t}' for t in prot[last] if t not in OM]}")
    print(f"  of which the prover found a piece in this run (source 'prover'): {[f't{t}' for t in BEY['tokens'] if any((y.get('sources') or {}).get('prover') for y in S_ if y['tid'] == t and y['solved'])]}")
    kinds = collections.Counter((c["round"], v["kind"]) for c in C for v in c["results"].values())
    routes = collections.Counter((c["round"], (c.get("route") or {}).get("kind", "none")) for c in C)
    print("\ncoach outcomes by round:", {r_: dict({k_: n_ for (rr, k_), n_ in kinds.items() if rr == r_}, **{"route_" + k_: n_ for (rr, k_), n_ in routes.items() if rr == r_ and k_ != "none"}) for r_ in rounds})
    RR = jl(f"{D}/res.jsonl")
    print("\n| prover | round | items | items proved | attempts |\n|---|---|---|---|---|")
    for a in ("P", "S"):
        for r_ in rounds:
            x_ = [r for r in RR if r["arm"] == a and r["round"] == r_]
            if x_: print(f"| {a} | {r_} | {len(x_)} | {sum(bool(r['proofs']) for r in x_)} | {sum(r['n'] for r in x_)} |")
    def sign(b, c):
        n = b + c; k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    seen = set(); onlyP = onlyS = both = 0                         # v3 rounds: identical items and prompts, items neither proved before
    for r_ in [r for r in rounds if r >= 5]:
        by = collections.defaultdict(dict)
        for r in RR:
            if r["round"] == r_ and r["arm"] in ("P", "S"): by[(r["tid"], r["item"])][r["arm"]] = bool(r["proofs"])
        for k, v in by.items():
            if len(v) < 2 or k in seen: continue
            onlyP += v["P"] and not v["S"]; onlyS += v["S"] and not v["P"]; both += v["P"] and v["S"]
            if v["P"] or v["S"]: seen.add(k)
    print(f"\nspecialist vs general prover (v3 rounds, same items and prompts, first time proved): only S {onlyS}, only P {onlyP}, both {both} (p = {sign(onlyS, onlyP):.3f})")
    g3 = [r for r in RR if r.get("gen_tokens")]; per = sum(r["gen_tokens"] for r in g3) / max(1, sum(r["n"] for r in g3))
    print(f"small-prover tokens generated: v3 rounds {sum(r['gen_tokens'] for r in g3) / 1e6:.1f}M (measured; {per:.0f} per attempt); "
          f"v2 rounds about {per * sum(r['n'] for r in RR if r['arm'] in ('P', 'S') and r['round'] <= 4) / 1e6:.1f}M (estimated from attempts x that mean)")
    print(f"infrastructure failures (retried once): {len(jl(f'{D}/infra.jsonl'))}")
    A_ = [a for a in jl(f"{D}/audit.jsonl") if not a.get("v2")]; print(f"strict audit (v3): {sum(a['ok'] for a in A_)}/{len(A_)} pass" + "".join(f"\n  FAIL {a['arm']} t{a['tid']}: {a['why']}" for a in A_ if not a["ok"]))
    for b in jl(f"{D}/barb.jsonl"): print(f"bar B t{b['tid']} ({b['arm']} r{b['round']}): Opus re-proves {b['opus_pieces']} prover-found pieces; tree compiles with them: {b['barB']}")
    print(f"\nOpus spend: coach ${cu(C, 'cost'):.2f} (v3 rounds ${cu([c for c in C if c['round'] >= 5], 'cost'):.2f}); omatch ${sum(u['cost'] for y in OM.values() for u in y['use'] if u):.2f}; "
          f"bar B ${sum(u['cost'] for b in jl(f'{D}/barb.jsonl') if not b.get('v2') for u in b['use'] if u):.2f}")
    sys.exit()
