"""Factorized particle search (FPS): the stage-2 code of the factorized-search study (spec: docs/self_extension/PLAN_FACTORIZED_SEARCH.md
section 3). NOT pre-registered yet: the stage-2 test needs its pre-registration and the frozen very-hard set. Pilot on development items only.

Every arm gets the same per-item Opus budget --budget B in TOTAL tokens (context read incl. cached + output, every billed call). An arm
stops working on an item once the item's cumulative tokens reach B (the in-flight call finishes and its result counts) or the item is
solved. Every Opus call is logged per item in use.jsonl; the cumulative tokens at the moment of a solve are recorded (censored
time-to-solve curves). Everyone sees BOTH lemma lists (the library-wide list T.libtext and the same-region search B.context).

Arms (modes; state in runs/bp/fps/NAME/):
  retry   Opus alone: fresh sessions of 4 attempts with Lean's feedback (B.opus_task's prompt and history format) until solved or B.
  loop    factorized search with the small provers:
          - plans: the clean-round ladder (teach.jsonl; charged at the ledger-mean ladder cost) + up to 2 NEW Opus plans, each asked
            for a substantively different route (charged to the item); all steps start open (nothing is reused from earlier runs);
          - coach (Opus, adaptive3's moves: prove / split / route) on a SHORT progress report per blocking piece (pass counts, at most
            2 best failed attempts with truncated Lean errors, nearby proved pieces), not the history; work items round-robin over
            plans in order of verified progress;
          - executor: a defensive mixture of the untrained prover and the practised ones (base : bpc3 : bpc3s1 = 2 : 2 : 1 per 16-sample
            chunk), on every open piece; a piece stops being sampled as soon as it is proved;
          - allocation by value: samples per piece = N x (0.5 + 1.5 x the plan's fraction of proved steps), x 0.25 for a plan with no
            progress and no coach move for 2 rounds; clamped to [16, 4N];
          - practice hook (per-round LoRA) not used in this version (see train_hook);
          - solved when any plan or route resolves and the whole file compiles; strict audit of every solve (adaptive3's checks).
  self    the same loop with Opus's own attempts (2 per open piece per round, as in hunt_C_selfcoach) replacing the small provers.
  report  per arm: solves within B, tokens to solve, dollars, and why each unsolved item failed (budget / no plan made progress /
          a piece nobody proved).
  dry     no Opus, no Lean: contexts, prompts and allocation for the first item.
Usage: python3 scripts/analysis/fps.py MODE NAME --items PATH --budget B [--rounds 6] [--n 64] [--plans 3] [--par 4] [--only t1,t2]
       [--batch 8 (candidates per Lean batch; a piece's batches run in parallel)] [--cap-usd X (stop when this OPUS_TAG's ledger
       spend reaches X)]
Parallel Opus calls on one item (self arm) start only if spent + (in flight + 1) x the mean call fits in B, else wait; so an item
overshoots B by at most one call. Practice stops sampling as soon as some plan resolves (the solve check follows).
Env: LEAN_REMOTE, LEAN_THREADS=2, LEAN_MEM=16000, BP_SLOTS, OPUS_TAG."""
import collections, concurrent.futures as cf, hashlib, itertools, json, os, re, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B

MODE, NAME = sys.argv[1], sys.argv[2]
D = os.path.join(B.ROOT, "runs/bp/fps", NAME); os.makedirs(D, exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
BUDGET = B.arg("--budget", 500000); ROUNDS = B.arg("--rounds", 6); N = B.arg("--n", 64); CH = 16; BATCH = B.arg("--batch", 8)
NPLANS = B.arg("--plans", 3); CAP_USD = B.arg("--cap-usd", 0.0)
MAXIT = {"loop": 15, "self": 10}; MAXW, NATT = 3, 2
THM = "@thm"; lock = threading.Lock(); RUNS = {}
# 1 Jan 2027 (ledger #50): a proof that uses exact?/apply? counts as verified only after it compiles in its assembled file (file prefix +
# its dependency closure with proofs, dependencies first + the piece). The piece check compiles it after sorry'd facts, and the search
# could close the goal with one of them (e.g. an unproved earlier step of the plan) without naming it, so no dependency was recorded.
SEARCH_TAC = re.compile(r"(?<![\w'.])(exact\?|apply\?)"); SEARCH_RECHECK = os.environ.get("FPS_SEARCH_RECHECK", "1") == "1"
# 1 Jan ~21:10: first, each search call is replaced by the tactic Lean reports for it ("Try this") in the piece's full check context, with
# the board pieces that tactic names recorded as dependencies; only a proof where that fails goes to the assembled-file re-check.
TRY_MSG = re.compile(r"Try th(?:is|ese):\s*\n?((?:[ \t]*\[apply\][^\n]*\n?|[ \t]+[^\n]*\n?)+)")
def _sh(*a): return hashlib.sha1("\0".join(a).encode()).hexdigest()
LADDER_EST = dict(ctx=20862, out=13735, cost=0.328)      # adaptive3's TEACH: mean Opus usage per clean-round ladder call (ledger, 389 calls)
FAMILY = {"base": ("bpbase2w@8301", "bpbase5g2@8322", "bpbase5g3@8323", "bpb3g0@8307", "bpb6g4@8332", "bpb6g6@8336", "bpb6g3@8343"),
          "bpc3": ("bpc3@8320", "bpc3@8321", "bpc3@8325", "bpc3@8327"), "bpc3s1": ("bpc3s1@8324",)}
SCHED = ("base", "bpc3", "base", "bpc3", "bpc3s1")      # the defensive mixture, one family per 16-sample chunk
SCHED_START = itertools.count()


class BudgetStop(Exception): pass


def W(path, rec):
    with lock, open(path, "a") as f: f.write(json.dumps(rec) + "\n")


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"; print(line, flush=True)
    with lock, open(f"{D}/log.txt", "a") as f: f.write(line + "\n")


# ---------------------------------------------------------------- items and task data
def items():
    I_ = json.load(open(B.arg("--items", f"{D}/items.json"))); only = B.arg("--only", "")
    if not os.path.exists(f"{D}/items.json"): json.dump(I_, open(f"{D}/items.json", "w"), indent=1)
    return [x for x in I_ if str(x["tid"]) in only.split(",")] if only else I_


def run_data(run):
    with lock:
        if run not in RUNS:
            rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd)
            RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                             L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")})
        return RUNS[run]


INFO = {}
def tinfo(x):
    """(lib with BOTH lists, prefix without the target's doc comment, task, clean-round ladder record)."""
    if x["tid"] not in INFO:
        Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; r = Dd["L"][x["key"]]
        tp, rlib = T.context(t, Dd["tasks"], Dd["order"])
        INFO[x["tid"]] = (T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n" + rlib, tp, t, r)
    return INFO[x["tid"]]


# ---------------------------------------------------------------- Opus usage per (arm, item), budget, pilot cap
SPENT = collections.defaultdict(lambda: dict(tot=0, out=0, cost=0.0)); TAGSPENT = [None]


def load_spent():
    for u in jl(f"{D}/use.jsonl"):
        s = SPENT[(u["arm"], u["tid"])]; s["tot"] += u["ctx"] + u["out"]; s["out"] += u["out"]; s["cost"] += u["cost"]


def tag_spent(count=False):
    tag = os.environ.get("OPUS_TAG", ""); tot = 0.0; n = 0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("tag") == tag: tot += r.get("cost", 0); n += 1
    return (tot, n) if count else tot


def charge(arm, tid, kind, u):
    rec = dict(arm=arm, tid=tid, kind=kind, ctx=u["ctx"], out=u["out"], cost=u["cost"], t=time.strftime("%H:%M:%S"))
    with lock:
        s = SPENT[(arm, tid)]; s["tot"] += u["ctx"] + u["out"]; s["out"] += u["out"]; s["cost"] += u["cost"]
        if TAGSPENT[0] is not None and kind != "ladder_est": TAGSPENT[0] += u["cost"]
        with open(f"{D}/use.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")


INFLIGHT = collections.Counter(); CALLS = collections.defaultdict(lambda: [0, 0])     # in-flight calls per (arm, item); [calls, tokens] per arm
def over(arm, tid): return SPENT[(arm, tid)]["tot"] >= BUDGET
def est(arm): c, tk = CALLS[arm]; return tk / c if c else 30000


def ocall(arm, tid, kind, prompt):
    """One budgeted Opus call: refused if the item's budget (or the pilot cap) is spent; every billed attempt is charged to the item."""
    if over(arm, tid): raise BudgetStop(f"t{tid} budget {BUDGET} reached")
    if CAP_USD:     # 1 Jan ~22:20: the tag cap is a dollar gate on the TRUE tag total (re-read from the ledger before every call, so calls
        while True:  # by other processes under the same tag count), plus this process's in-flight calls at the tag's mean cost per call
            with lock:
                tot, ncall = tag_spent(count=True); TAGSPENT[0] = tot; infl = sum(INFLIGHT.values())
                if tot >= CAP_USD: raise BudgetStop(f"tag cap ${CAP_USD} reached (true total ${tot:.2f})")
                if not infl or tot + (infl + 1) * (tot / ncall if ncall else 0.3) <= CAP_USD: break
            time.sleep(5)
    while True:     # parallel calls on one item (self arm): a new call starts only if spent + (in flight + 1) x mean call fits in B;
        with lock:  # otherwise wait for the in-flight calls, then re-check. Alone, a call starts whenever spent < B (finish it, then stop).
            if over(arm, tid): raise BudgetStop(f"t{tid} budget {BUDGET} reached")
            k = INFLIGHT[(arm, tid)]
            if not k or SPENT[(arm, tid)]["tot"] + (k + 1) * est(arm) <= BUDGET: INFLIGHT[(arm, tid)] += 1; break
        time.sleep(3)
    try:
        B._ouse.all = []; o = B.opus(prompt); us = list(B._ouse.all)
    finally:
        with lock: INFLIGHT[(arm, tid)] -= 1
    for u in us: charge(arm, tid, kind, u)
    with lock: CALLS[arm][0] += 1; CALLS[arm][1] += sum(u["ctx"] + u["out"] for u in us)
    return o or ""


def opus_task_b(arm, tid, kind, t, prefix, lib, rounds):
    """B.opus_task with a budget check before every attempt and per-attempt usage. -> dict(ok, proof, rounds, att, cum)."""
    code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
    hist, att, cum, err = [], [], [], ""
    for r in range(rounds):
        try: o = ocall(arm, tid, kind, prompt + "".join(hist))
        except BudgetStop as e: return dict(ok=False, why=f"BUDGET {e}", rounds=r, att=att, cum=cum, budget=True)
        p = B.extract(o, t["name"])
        for k in range(4):                                     # an INFRA check is re-run, never counted as an attempt
            ok, err = B.check(t, prefix, [p])[0]
            if not err.startswith("INFRA"): break
            time.sleep(60 * (k + 1))
        cum.append(dict(ok=ok, tot=SPENT[(arm, tid)]["tot"], usd=round(SPENT[(arm, tid)]["cost"], 3)))
        if ok: return dict(ok=True, proof=p, rounds=r + 1, att=att, cum=cum)
        if err.startswith("INFRA"): return dict(ok=False, why=err, rounds=r + 1, att=att, cum=cum, infra=True)
        att.append(dict(proof=p, err=(err or "no proof found")[:3000]))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    return dict(ok=False, why=err[:400], rounds=rounds, att=att, cum=cum)


# ---------------------------------------------------------------- strict audit (adaptive3's checks)
def decls_of(src):
    ds = [B.split_decl(b) for b in B.blocks(src.strip("\n")) if B.split_decl(b)]
    return [(re.search(r"(?:theorem|lemma)\s+(\S+)", d[0]).group(1), d) for d in ds if re.search(r"(?:theorem|lemma)\s+(\S+)", d[0])]
nz = lambda q: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", q, flags=re.S)).strip()
STD = {"propext", "Classical.choice", "Quot.sound"}


def real_head(x):
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
    return (real[:m.start()] if m else real) + "\n\n"


def compile_check(head, src, names):
    for k in range(3):
        why = []; rc, o = B.lean(head + src.strip("\n") + "\n\n" + "".join(f"#print axioms {n_}\n" for n_ in names)); first = head.count("\n") + 1
        if o.startswith("error:"): why = ["INFRA " + o[:100]]; time.sleep(60 * (k + 1)); continue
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
    return why


# ---------------------------------------------------------------- retry arm
def run_retry(x):
    tid = x["tid"]; arm = "retry"; Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    prefix, rlib = B.context(t, Dd["tasks"], Dd["order"]); lib = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n" + rlib
    rec = dict(arm=arm, tid=tid, name=x["name"], sessions=0, attempts=[], ok=False)
    while not over(arm, tid):
        m = opus_task_b(arm, tid, "retry", t, prefix, lib, 4); rec["sessions"] += 1
        rec["attempts"] += m["cum"]
        if m.get("infra"): rec["infra"] = True; break
        if m["ok"]:
            src = t["stmt"] + " :=" + m["proof"].rstrip() + "\n"; why = compile_check(real_head(x), src, [n_ for n_, _ in decls_of(src)][-1:])
            if not why: rec.update(ok=True, proof=m["proof"], solve_tot=m["cum"][-1]["tot"], solve_usd=m["cum"][-1]["usd"]); break
            rec.setdefault("audit_fails", []).append(why[:3]); continue        # a proof that fails the strict audit is not a solve; keep going
        if m.get("budget"): break
    rec.update(spent=dict(SPENT[(arm, tid)]), stop="solved" if rec["ok"] else ("infra" if rec.get("infra") else "budget"))
    W(f"{D}/retry.jsonl", rec); log(f"RETRY t{tid} {x['name'][:40]}: {rec['stop']} after {len(rec['attempts'])} attempts, {rec['spent']['tot']} tokens, ${rec['spent']['cost']:.2f}")


# ---------------------------------------------------------------- the factorized search: trees with several plans
def uses(name, proof): return re.search(r"(?<![\w'])" + re.escape(name) + r"(?![\w'])", proof or "") is not None


class Theorem:
    """State of one theorem in one arm (loop or self): plans, pieces, proofs; persisted in ARM/trees/TID.json and ARM/res.jsonl."""

    def __init__(self, arm, x):
        self.arm, self.x, self.tid = arm, x, x["tid"]; self.A = f"{D}/{arm}"; os.makedirs(f"{self.A}/trees", exist_ok=True)
        self.f = f"{self.A}/trees/{self.tid}.json"
        self.tt = json.load(open(self.f)) if os.path.exists(self.f) else None
        self.PP = collections.defaultdict(list); self.REC = collections.defaultdict(list)       # proofs / practice records per piece
        for y in jl(f"{self.A}/res.jsonl"):
            if y["tid"] == self.tid:
                self.REC[y["item"]].append(y)
                for p in y.get("proofs", []):
                    if p not in self.PP[y["item"]]: self.PP[y["item"]].append(p)
        self.pend = {}; self.srch = {}; self.srch_todo = {}       # search-proof re-checks: key -> ok (persisted), key -> (n, p, deps) pending
        self.subst = {}; self.sub_todo = {}                          # search substitution: sha1(n, p) -> replaced proof or "" (failed); pending
        for y in jl(f"{self.A}/search_recheck.jsonl"):
            if y["tid"] == self.tid: self.srch[y["key"]] = y["ok"]
        for y in jl(f"{self.A}/search_subst.jsonl"):
            if y["tid"] == self.tid: self.subst[y["key"]] = y["proof"]

    def save(self):
        json.dump(self.tt, open(self.f + ".tmp", "w")); os.replace(self.f + ".tmp", self.f)

    # -- structure
    def plans(self): return self.tt["plans"]
    def plan_of(self, n): return self.tt["nodes"][n]["plan"]
    def P(self, pid): return next(p for p in self.plans() if p["id"] == pid)
    def stmt(self, n): return self.tt["nodes"][n]["stmt"]

    def all_nodes(self):
        out = []
        for p in self.plans():
            for s in p["steps"]: out += self.tt["order"].get(s, []) + [s]
        return out

    def add_plan(self, pid, kind, steps, asm, R, deps=None):
        nd = self.tt["nodes"]
        for nm, st in steps: nd[nm] = dict(stmt=st, plan=pid, step=nm, parent=None, round=R, depth=0)
        names = [nm for nm, _ in steps]
        self.tt["plans"].append(dict(id=pid, kind=kind, steps=names, asm=asm, deps=deps if deps is not None else [m for m in names if uses(m, asm)] or names,
                                     round=R, last_move=R))

    # -- resolution
    def _closure(self, RS, deps):
        order, vis = [], set()
        def topo(m):
            if m in vis: return
            vis.add(m)
            for d in RS[m][2]: topo(d)
            order.append(m)
        for d in deps: topo(d)
        return order

    def _skey(self, RS, n, p, deps):
        return hashlib.sha1("\0".join([n, p] + [f"{m}\1{RS[m][1]}" for m in self._closure(RS, deps)]).encode()).hexdigest()

    def _search_ok(self, RS, n, p, deps):
        """the rule (ledger #50): an exact?/apply? proof counts only if its assembled-file re-check passed; unknown -> queued, not counted."""
        if not SEARCH_TAC.search(B.S.strip_comments(p or "")): return True
        k = self._skey(RS, n, p, deps)
        if k in self.srch: return self.srch[k]
        self.srch_todo[k] = (n, p, list(deps)); return False

    def _option(self, n, src, p, deps, nodes, chk):
        """with the rule on: a search proof is replaced by its substituted form if that exists; None = substitution not tried yet."""
        if not chk or not SEARCH_TAC.search(B.S.strip_comments(p or "")): return (src, p, deps)
        h = _sh(n, p)
        if h not in self.subst: self.sub_todo[h] = (n, p); return None
        p2 = self.subst[h]
        if not p2: return (src, p, deps)                      # substitution failed: the assembled-file re-check decides
        return (src, p2, sorted(set(deps) | {m for m in nodes if m != n and uses(m, p2)}))

    def _substitute(self, n, p):
        """-> (replaced proof or "", note), or None on infra. The piece's full check context (every fact any check could have shown)."""
        lib, c = self.ctx(n); pc = B.S.strip_comments(p)
        rc, o = B.lean(c + "\n\n" + self.stmt(n) + " :=" + pc.rstrip() + "\n")
        if o == "error: timeout" or o.startswith("error:"): return None
        sug = []
        for m in TRY_MSG.finditer(o):
            ls = [l.strip() for l in m.group(1).split("\n") if l.strip()]
            s_ = re.sub(r"^\[apply\]\s*", "", ls[0]) if ls else ""; k = 1
            while k < len(ls) and not ls[k].startswith("[apply]"): s_ += " " + ls[k]; k += 1
            sug.append(s_)
        ncall = len(SEARCH_TAC.findall(pc))
        if len(sug) != ncall or any("?_" in s_ or "Remaining subgoals" in s_ for s_ in sug): return "", f"{len(sug)} closing suggestions for {ncall} calls"
        it = iter(sug); p2 = SEARCH_TAC.sub(lambda m: next(it), pc)
        rc, o = B.lean(c + "\n\n" + self.stmt(n) + " :=" + p2.rstrip() + "\n")
        if o == "error: timeout" or o.startswith("error:"): return None
        first = c.count("\n") + 3; errs = T.errors_after(o, first)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        if rc != 0 or errs or sor: return "", "replaced proof does not compile: " + "; ".join(e[:120] for _, e in errs[:1])
        return p2, "; ".join(sug)[:300]

    def recheck_search(self):
        """substitute the queued search proofs, then run the queued assembled-file re-checks (in parallel), re-resolve, repeat until nothing
        new is queued. Called by try_solve, so at every solve check (after every phase of fps/e2 runs)."""
        for it in range(20):
            self.srch_todo = {}; self.sub_todo = {}; RS = self.resolve()
            if self.sub_todo:
                sub = dict(self.sub_todo)
                with cf.ThreadPoolExecutor(min(8, len(sub))) as ex: res = list(ex.map(lambda kv: (kv[0], kv[1][0], self._substitute(*kv[1])), sub.items()))
                for h, n, r_ in res:
                    if r_ is None: continue
                    self.subst[h] = r_[0]
                    W(f"{self.A}/search_subst.jsonl", dict(tid=self.tid, item=n, key=h, proof=r_[0], note=r_[1], t=time.strftime("%H:%M:%S")))
                    log(f"{self.arm} t{self.tid} search substitution: {n[-40:]}: " + (f"replaced ({r_[1][:100]})" if r_[0] else f"failed ({r_[1][:100]})"))
                continue
            todo = dict(self.srch_todo)
            if not todo: return RS
            lib, tp, t, r = tinfo(self.x)
            def one(kv):
                k, (n, p, deps) = kv; head = tp + "\n\n"; src = head
                for m in self._closure(RS, deps): src += self.stmt(m) + " :=" + RS[m][1].rstrip() + "\n\n"
                a = src.count("\n") + 1; src += self.stmt(n) + " :=" + p.rstrip() + "\n"
                rc, o = B.lean(src)
                if o == "error: timeout" or o.startswith("error:"): return k, n, None, o[:120]
                errs = T.errors_after(o, head.count("\n") + 1)
                sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= head.count("\n") + 1]
                return k, n, (rc == 0 and not errs and not sor), ("; ".join(e[:160] for _, e in errs[:2]) + (" [sorry]" if sor else ""))
            with cf.ThreadPoolExecutor(min(8, len(todo))) as ex: res = list(ex.map(one, todo.items()))
            new = 0
            for k, n, ok, why in res:
                if ok is None: continue                          # infra: stays unverified, re-queued at the next call
                self.srch[k] = ok; new += 1
                W(f"{self.A}/search_recheck.jsonl", dict(tid=self.tid, item=n, key=k, ok=ok, why=why[:300], t=time.strftime("%H:%M:%S")))
                if not ok: log(f"{self.arm} t{self.tid} search re-check: {n[-40:]} does not compile in its assembled file: {why[:120]}")
            if not new: return RS
        return self.resolve()

    def resolve(self, bad=frozenset(), search=None):
        """name -> (source, proof, deps) for every proved piece; THM -> (plan id, None, deps) when some plan's pieces are all proved.
        Order-free (1 Jan 2027): a fixed point, so a piece may depend on pieces of plans created after its own; a prover proof depends on
        every board piece it names. The old single pass in plan order (resolve_ordered) could never verify a piece whose proof uses a
        LATER plan's lemma (ledger #49). With SEARCH_RECHECK (default; search=False turns it off), an exact?/apply? proof counts only after
        its assembled-file re-check passed (ledger #50; recheck_search runs the queued checks)."""
        chk = SEARCH_RECHECK if search is None else search
        nodes = self.all_nodes(); RS = {}; self.pend = {}; opts = {}
        for n in nodes:
            o = [("prover", p, [m for m in nodes if m != n and uses(m, p)]) for p in self.PP.get(n, [])]
            o += [("opus" if not a["deps"] else "asm", a["proof"], a["deps"]) for a in reversed(self.tt["asm"].get(n, []))]
            o = [z for z in (self._option(n, *z_, nodes, chk) for z_ in o) if z is not None]
            opts[n] = [z for z in o if (n, z[1]) not in bad]
        changed = True
        while changed:
            changed = False
            for n in nodes:
                if n in RS: continue
                for src, p, deps in opts[n]:
                    if all(d in RS for d in deps) and (not chk or self._search_ok(RS, n, p, deps)): RS[n] = (src, p, deps); changed = True; break
        for n in nodes:
            if n not in RS:
                miss = [[d for d in deps if d not in RS] for src, p, deps in opts[n] if src == "prover"]
                miss = [m for m in miss if m]             # an option whose dependencies are all verified waits on nothing: its search re-check failed or is queued, so the piece stays open
                if miss: self.pend[n] = min(miss, key=len)
        for p in self.plans():
            if (THM, p["id"]) not in bad and all(d in RS for d in p["deps"]): RS[THM] = (p["id"], None, list(p["deps"])); break
        return RS

    def resolve_ordered(self, bad=frozenset()):
        """the single pass in plan order used by every run before 1 Jan 2027 ~19:45 (kept to compare)."""
        RS, seen = {}, []; self.pend = {}
        for n in self.all_nodes():
            dd = lambda p: [m for m in seen if uses(m, p)]
            opts = [("prover", p, dd(p)) for p in self.PP.get(n, [])]
            opts += [("opus" if not a["deps"] else "asm", a["proof"], a["deps"]) for a in reversed(self.tt["asm"].get(n, []))]
            for src, p, deps in opts:
                if (n, p) not in bad and all(d in RS for d in deps): RS[n] = (src, p, deps); break
            if n not in RS:
                miss = [[d for d in deps if d not in RS] for src, p, deps in opts if src == "prover" and (n, p) not in bad]
                if miss: self.pend[n] = min(miss, key=len)
            seen.append(n)
        for p in self.plans():
            if (THM, p["id"]) not in bad and all(d in RS for d in p["deps"]): RS[THM] = (p["id"], None, list(p["deps"])); break
        return RS

    def progress(self, p, RS): return sum(s in RS for s in p["steps"]) / max(1, len(p["steps"]))

    def ranked_plans(self, RS): return sorted(self.plans(), key=lambda p: (-self.progress(p, RS), p["round"]))

    def blocking(self, RS, cap):
        """the deepest unproved pieces that block the theorem, round-robin over plans in order of verified progress."""
        if THM in RS: return []
        def deepest(n, seen):
            if n in seen: return []
            seen.add(n)
            if n in self.pend: return [m for d in self.pend[n] for m in deepest(d, seen)]
            ent = self.tt["asm"].get(n, [])
            if not ent: return [n]
            unres = [d for d in ent[-1]["deps"] if d not in RS]
            return [n] if not unres else [m for d in unres for m in deepest(d, seen)]
        lists = []
        for p in self.ranked_plans(RS):
            L_ = []
            for s in p["deps"]:
                if s not in RS: L_ += [m for m in deepest(s, set()) if m not in L_]
            lists.append(L_)
        out = []
        for k in range(max([len(L_) for L_ in lists] + [0])):
            for L_ in lists:
                if k < len(L_) and L_[k] not in out: out.append(L_[k])
        return out[:cap]

    # -- contexts
    def ctx(self, n, allowed=None):
        """(lib, context) for piece n: the file prefix; for a plan step, the earlier steps of its plan as facts; for a route lemma, the
        proved pieces of the other plans; then the pieces before n in its step's list (only proved ones if `allowed` is given)."""
        lib, tp, t, r = tinfo(self.x); nd = self.tt["nodes"][n]; p = self.P(nd["plan"]); g = nd["step"]
        lst = self.tt["order"].get(g, []); pre = lst if n == g else lst[:lst.index(n)]
        pre = [m for m in pre if allowed is None or m in allowed]
        facts = p["steps"][:p["steps"].index(g)]
        if p["kind"] == "route":
            facts = [m for q in self.plans() if q["id"] != p["id"] for m in q["steps"] if allowed is None or m in allowed] + facts
        c = tp + ("\n\n" + "\n\n".join(self.stmt(m) + " := by\n  sorry" for m in facts) if facts else "")
        c += ("\n\n" + "\n\n".join(self.stmt(m) + " := by\n  sorry" for m in pre) if pre else "")
        return lib, c

    # -- solve
    def build_src(self, RS):
        lib, tp, t, r = tinfo(self.x); need = set()
        def mark(n):
            if n in need: return
            need.add(n)
            for d in RS[n][2]: mark(d)
        for d in RS[THM][2]: mark(d)
        order, vis = [], set()                    # dependencies first (topological), so a piece may use a later plan's lemma
        def topo(n):
            if n in vis: return
            vis.add(n)
            for d in RS[n][2]: topo(d)
            order.append(n)
        for n in self.all_nodes():
            if n in need: topo(n)
        head = tp + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
        for n in order:
            blk = self.stmt(n) + " :=" + RS[n][1].rstrip() + "\n\n"; ranges.append((n, RS[n][1], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        src += t["stmt"] + " :=" + self.P(RS[THM][0])["asm"].rstrip() + "\n"
        return head, src, ranges

    def try_solve(self):
        if SEARCH_RECHECK: self.recheck_search()
        bad = set()
        for it in range(8):
            RS = self.resolve(bad=frozenset(bad))
            if THM not in RS: return dict(solved=False)
            head, src, ranges = self.build_src(RS)
            rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
            if o == "error: timeout" or o.startswith("error: ssh"): return dict(solved=False, infra=True)
            sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
            if rc == 0 and not errs and not sor and not o.startswith("error:"):
                return dict(solved=True, via=RS[THM][0], src=src[len(head) - 1:], sources=dict(collections.Counter(RS[n][0] for n, _, _, _ in ranges)))
            badn = [(n, p) for n, p, a, b in ranges if any(a <= l_ <= b for l_, _ in errs) or any(a <= int(m.group(1)) <= b for m in sor)]
            if badn: bad |= set(badn)
            elif errs or sor: bad.add((THM, RS[THM][0]))
            else: return dict(solved=False, why=o[-200:])
        return dict(solved=False, why="gave up after 8 repairs")

    def audit(self, y):
        lib, tp, t, r = tinfo(self.x); why = []
        dl = decls_of(y["src"]); names = [n_ for n_, _ in dl]
        if not dl or T.short(names[-1]) != T.short(t["name"]) or nz(dl[-1][1][0] + dl[-1][1][1]) != nz(t["stmt"]): why.append("theorem statement differs")
        for n_, d in dl[:-1]:
            want = self.tt["nodes"].get(n_, {}).get("stmt")
            if want is None: why.append(f"unknown declaration {n_}")
            elif nz(d[0] + d[1]) != nz(want): why.append(f"{n_} statement differs")
        miss = [s_ for s_ in self.P(y["via"])["deps"] if s_ not in names]
        if miss: why.append(f"plan pieces missing: {miss[:3]}")
        if B.S.BANNED.search(B.S.strip_comments(y["src"])): why.append("banned token")
        why += compile_check(real_head(self.x), y["src"], names)
        return why


# ---------------------------------------------------------------- plans
DIFFERENT = ("\n\nPlans already proposed for this theorem are listed below (statements only). Write a SUBSTANTIVELY DIFFERENT route: a different "
             "key idea or decomposition with different intermediate statements, not a rewording or reordering of these.\n")


def init_plans(th, R=0):
    """plan p0 = the clean-round ladder (charged at the ledger-mean ladder cost); p1.. = new Opus plans, each told the earlier plans."""
    x = th.x; arm, tid = th.arm, th.tid; lib, tp, t, r = tinfo(x); short = T.short(t["name"])
    if th.tt is None:
        th.tt = dict(plans=[], nodes={}, order={}, asm={}, plan_calls=[]); th.add_plan("p0", "ladder", r["steps"], r["assembly"], R, deps=[s for s, _ in r["steps"]])
        charge(arm, tid, "ladder_est", LADDER_EST); th.save()
    for k in range(len(th.tt["plan_calls"]) + 1, NPLANS):
        prev = "\n\n".join(f"-- plan {p['id']}:\n" + "\n".join(th.stmt(s) + " := by sorry" for s in p["steps"]) for p in th.plans())
        code = lib + tp + "\n\n" + t["stmt"] + " := by\n  sorry"
        prompt = T.TEACH_BRIEF.replace("{short}", f"{short}_p{k}") + DIFFERENT + "```lean4\n" + prev[-6000:] + "\n```\n\n```lean4\n" + code[-30000:] + "\n```"
        hist = ""; rec = dict(k=k, ok=False, calls=0)
        for call in range(2):
            try: o = ocall(arm, tid, "plan", prompt + hist)
            except BudgetStop: rec["budget"] = True; break
            rec["calls"] += 1; steps, asm = T.parse_ladder(o, t)
            steps = [(nm, st) for nm, st in steps if T.short(nm).startswith(f"{short}_p{k}_step") and nm not in th.tt["nodes"]]
            ok, err = T.validate(tp, steps, t, asm) if steps else (False, "no steps named " + f"{short}_p{k}_stepN")
            rec.update(ok=ok, why=err[:300], n_steps=len(steps))
            if ok:
                th.add_plan(f"p{k}", "plan", steps, asm, R); break
            if err.startswith("INFRA"): break
            hist = T.REPAIR.format(err=err[:3000])
        th.tt["plan_calls"].append(rec); th.save()
        log(f"{arm} t{tid} plan p{k}: {'ok %d steps' % rec.get('n_steps', 0) if rec['ok'] else 'FAILED ' + rec.get('why', '')[:100]}")
        if rec.get("budget"): raise BudgetStop("budget during plan generation")


# ---------------------------------------------------------------- coach (Opus): adaptive3's moves on a short progress report
COACH = """You are the COACH of a small automated Lean prover (a 7B model) on one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. The theorem could not be proved directly. Instead, PLANS are being completed piece by piece: each plan is a list of stepping-stone lemmas plus a proof of the theorem from them; there may also be ROUTES (other proofs of the theorem from other lemmas). The prover writes SHORT proofs well (`simp`, `rw`, `exact`, `apply`, `constructor`, `linarith`, `nlinarith`, `omega`, `ring`, `field_simp`, `positivity`, `aesop`, a named lemma) but cannot plan; every round it attempts every open piece about {n} times, and Lean checks everything.

Below are the plans so far as Lean code. Every piece is marked PROVED or NOT PROVED. A piece with smaller lemmas listed right before it, marked "proof from its lemmas checked", becomes proved as soon as those lemmas are proved. The theorem is proved as soon as ANY ONE plan or route has all its pieces proved.

The WORK ITEMS after the code are the deepest unproved pieces that block the most promising plans. For each one, read the short progress report (the prover's pass count, its best failed attempts with Lean's errors, and what it proved nearby), then do ONE of:
(a) PROVE it yourself: if the report and the proved pieces show you a way, write the item with a complete proof.
(b) SPLIT it: write at most 4 NEW smaller lemmas named `<item>_r{R}_1`, `<item>_r{R}_2`, ... (where <item> is the item's name), each followed by `:= by sorry`, then the item with its statement unchanged and a complete proof that uses them. Each new lemma must be TRUE, stated with every hypothesis it needs, and clearly easier than the item (never a restatement or generalisation of it); aim for lemmas the prover can do in a few lines, guided by where its attempts fail.
(c) SKIP it, if you write a ROUTE (below) that avoids it.
New lemmas are inserted right before the item, so everything before the item is in scope (same `variable`s, `open`s, namespaces).

ROUTE (optional, at most one): if the blocking pieces look false, or hopeless for the prover, write a NEW proof of the theorem: at most 4 NEW lemmas named `{thm}_route{R}_1`, ... (each `:= by sorry`), then the theorem `{thm}` with its statement unchanged and a complete proof using only these new lemmas, the pieces shown (prefer PROVED ones), and Mathlib. Route lemmas come after all plan pieces, so every piece shown is in scope. The same rules apply: true, fully stated, clearly easier, provable in a few lines.

Output, for each work item in the order given: a line `### ITEM <name>` followed by exactly one ```lean4 code block, or by the word SKIP. Then, if you write a route: a line `### ROUTE` followed by exactly one ```lean4 code block. Use only names that exist. No `sorry` except as the proofs of new lemmas; no `admit`, `native_decide` or new axioms."""


def plan_code(th, RS):
    lib, tp, t, r = tinfo(th.x); tt = th.tt; s = []
    mark = lambda n: "PROVED" if n in RS else ("NOT PROVED (proof from its lemmas checked)" if tt["asm"].get(n) and any(a["deps"] for a in tt["asm"][n]) else "NOT PROVED")
    for p in th.ranked_plans(RS):
        s.append(f"-- ===== {'ROUTE' if p['kind'] == 'route' else 'PLAN'} {p['id']} ({sum(x_ in RS for x_ in p['steps'])}/{len(p['steps'])} steps proved)")
        for st_name in p["steps"]:
            for m in tt["order"].get(st_name, []): s.append(f"{th.stmt(m)} := by sorry  -- {mark(m)}")
            s.append(f"{th.stmt(st_name)} := by sorry  -- {mark(st_name)}")
        s.append(f"-- the theorem via {p['id']}:\n{t['stmt']} :={p['asm'].rstrip()[:1200]}")
    return lib[-3000:] + tp[-8000:] + "\n\n" + "\n\n".join(s)


def report_item(th, n, RS):
    recs = th.REC.get(n, []); tries = sum(y["n"] for y in recs); ok = sum(y["npass"] for y in recs)
    who = "your own" if th.arm == "self" else "prover"
    out = [f"Progress report for `{n}`: {ok}/{tries} {who} attempts passed so far."]
    fs = sorted([f for y in recs for f in y.get("fails", [])], key=lambda f: (f[1].count("error"), -len(f[0])))[:2]
    for p, e in fs: out.append(f"A failed attempt:\n```lean4\n{p[:1000]}\n```\nLean: {e[:400]}")
    g = th.tt["nodes"][n]["step"]
    near = [m for m in th.tt["order"].get(g, []) + [g] if m in RS and RS[m][0] == "prover" and m != n][-2:]
    for m in near: out.append(f"Proved nearby: `{m}` with:\n```lean4\n{RS[m][1].strip()[:500]}\n```")
    return "\n".join(out)


def compile_new(head, lem, final_stmt, proof):
    for k in range(3):
        l2, err = compile_new0(head, lem, final_stmt, proof)
        if not err.startswith("INFRA"): return l2, err
        time.sleep(60 * (k + 1))
    return l2, err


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


def check_item(th, n, block, prefix):
    lem, proof = parse_block(block, n, prefix)
    lem = [l for l in lem if l["name"] not in th.tt["nodes"]]
    if proof is None: return None, None, [], [], "no proof of the item in the block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, None, [], [], "banned keyword in the item's proof"
    lib, c = th.ctx(n); lem, err = compile_new(c + "\n\n", lem, th.stmt(n), proof)
    if err: return None, None, [], [], err
    nd = th.tt["nodes"][n]; p = th.P(nd["plan"]); g = nd["step"]; lst = th.tt["order"].get(g, [])
    earlier = (lst if n == g else lst[:lst.index(n)]) + p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": earlier += [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]]
    deps = [m for m in earlier + [l["name"] for l in lem] if uses(m, proof)]
    return ("split" if lem else "prove"), proof, lem, deps, ""


def check_route(th, block, R):
    lib, tp, t, r = tinfo(th.x); thm = T.short(t["name"])
    lem, proof = parse_block(block, t["name"], f"{thm}_route{R}_"); lem = [l for l in lem if l["name"] not in th.tt["nodes"]]
    if proof is None: return None, "no proof of the theorem in the ROUTE block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, "banned keyword in the route's proof"
    known = th.all_nodes()
    head = tp + "\n\n" + "".join(th.stmt(m) + " := by\n  sorry\n\n" for m in known)
    lem, err = compile_new(head, lem, t["stmt"], proof)
    if err: return None, err
    deps = [m for m in known + [l["name"] for l in lem] if uses(m, proof)]
    return dict(lem=lem, proof=proof, deps=deps), ""


def coach_round(th, R):
    arm, tid, x = th.arm, th.tid, th.x; thm = T.short(tinfo(x)[2]["name"])
    RS = th.resolve(); items_ = th.blocking(RS, MAXW)
    if not items_: return None
    head = COACH.replace("{n}", str(N if arm == "loop" else NATT)).replace("{R}", str(R)).replace("{thm}", thm)
    prompt = head + "\n\n```lean4\n" + plan_code(th, RS) + "\n```\n\nWORK ITEMS:\n" + "\n\n".join(f"{k + 1}. `{n}`\n" + report_item(th, n, RS) for k, n in enumerate(items_))
    os.makedirs(f"{th.A}/prompts", exist_ok=True); open(f"{th.A}/prompts/c{R}_{tid}.txt", "w").write(prompt)
    rec = dict(tid=tid, round=R, items=items_, results={}, prompt_chars=len(prompt)); todo = list(items_) + ["@ROUTE"]; hist = ""; answers = []
    for call in range(2):
        try: o = ocall(arm, tid, "coach", prompt + hist)
        except BudgetStop as e: rec["budget"] = str(e); break
        answers.append(o); secs = {}
        for m in re.finditer(r"###\s*(?:ITEM\s+(\S+)|(ROUTE))[^\n]*\n(.*?)(?=###\s*(?:ITEM|ROUTE)|\Z)", o, re.S):
            secs["@ROUTE" if m.group(2) else m.group(1).strip("` ")] = m.group(3)
        errs = {}
        for n in todo:
            sec = secs.get("@ROUTE") if n == "@ROUTE" else next((v for k_, v in secs.items() if k_ != "@ROUTE" and T.short(k_) == T.short(n)), None)
            if n == "@ROUTE" and sec is None: continue
            if n != "@ROUTE" and sec is not None and sec.strip().upper().startswith("SKIP"): rec["results"][n] = dict(kind="skip"); continue
            cbs = re.findall(r"```lean4?\n(.*?)```", sec or "", re.S)
            if not cbs: errs[n] = "no ```lean4 block under `### " + ("ROUTE" if n == "@ROUTE" else "ITEM " + n) + "`"; continue
            if n == "@ROUTE":
                rt, err = check_route(th, cbs[-1], R)
                if err.startswith("INFRA"): rec["infra"] = True; break
                if err: errs[n] = err; continue
                pid = f"r{R}"
                while any(p["id"] == pid for p in th.plans()): pid += "b"
                th.add_plan(pid, "route", [(l["name"], l["stmt"]) for l in rt["lem"]], rt["proof"], R, deps=rt["deps"]); th.save()
                rec["route"] = dict(kind="route", id=pid, n_lemmas=len(rt["lem"]), deps=rt["deps"]); continue
            kind, proof, lem, deps, err = check_item(th, n, cbs[-1], f"{T.short(n)}_r{R}_")
            if err.startswith("INFRA"): rec["infra"] = True; break
            if err: errs[n] = err; continue
            nd = th.tt["nodes"][n]; g = nd["step"]; lst = th.tt["order"].setdefault(g, [])
            for l in lem:
                th.tt["nodes"][l["name"]] = dict(stmt=l["stmt"], plan=nd["plan"], step=g, parent=n, round=R, depth=nd["depth"] + 1)
                lst.insert(len(lst) if n == g else lst.index(n), l["name"])
            th.tt["asm"].setdefault(n, []).append(dict(round=R, proof=proof, deps=deps, kind=kind))
            th.P(nd["plan"])["last_move"] = R; th.save(); rec["results"][n] = dict(kind=kind, n_lemmas=len(lem), deps=deps)
        if rec.get("infra") or not errs or call == 1:
            for n, e in errs.items():
                if n == "@ROUTE": rec["route"] = dict(kind="failed", err=e[:400])
                else: rec["results"][n] = dict(kind="failed", err=e[:400])
            break
        todo = list(errs)
        hist = "\n\nYour answer:\n" + o[-6000:] + "\n\nThese did not compile:\n" + "\n".join(f"- `{'ROUTE' if n == '@ROUTE' else n}`: {e[:500]}" for n, e in errs.items()) + \
               "\nFix them. Output only these, same format (`### ITEM <name>` or `### ROUTE`, then one ```lean4 block each)."
    os.makedirs(f"{th.A}/answers", exist_ok=True); open(f"{th.A}/answers/c{R}_{tid}.txt", "a").write("\n\n======== REPAIR CALL ========\n\n".join(answers))
    W(f"{th.A}/coach.jsonl", rec)
    log(f"{arm} t{tid} coach r{R}: " + ", ".join(f"{n[-28:]}={v['kind']}" for n, v in rec["results"].items()) +
        (f", ROUTE={rec['route']['kind']}" if rec.get("route") else "") + (" INFRA" if rec.get("infra") else "") + f" [{SPENT[(arm, tid)]['tot']} tok]")
    if rec.get("budget"): raise BudgetStop(rec["budget"])
    return rec


# ---------------------------------------------------------------- practice: the executor mixture (loop) or Opus (self)
def open_items(th, R, cap):
    """open pieces, blocking first, then plan value, then deeper and newer pieces. -> [(piece, samples)]"""
    RS = th.resolve()
    if THM in RS: return []
    blk = set(th.blocking(RS, 99)); nd = th.tt["nodes"]
    cand = [n for n in th.all_nodes() if n not in RS and n not in th.pend]
    val = {}
    for p in th.plans():
        f = 0.5 + 1.5 * th.progress(p, RS)
        if R - max(p.get("last_move", p["round"]), last_progress(th, p, RS)) >= 2: f *= 0.25      # stalled plan: no progress, no coach move
        val[p["id"]] = f
    key = lambda n: (n not in blk, -val[nd[n]["plan"]], -nd[n]["depth"], -nd[n]["round"])
    out = []
    for n in sorted(cand, key=key)[:cap]:
        k = int(round(N * val[nd[n]["plan"]] / CH)) * CH
        out.append((n, max(CH, min(4 * N, k))))
    return out


def last_progress(th, p, RS):
    """the latest round in which a piece of plan p got a proof (from the practice records), or the plan's own round."""
    rs = [y["round"] for n in th.all_nodes() if th.tt["nodes"][n]["plan"] == p["id"] for y in th.REC.get(n, []) if y.get("npass")]
    return max(rs + [p["round"]])


RR = {}; RRL = threading.Lock()
def next_server(fam):
    with RRL:
        if fam not in RR: RR[fam] = itertools.cycle(SERVERS[fam])
        return next(RR[fam])


def practice_piece(th, R, n, nsamp, allowed, halt=None):
    """sample the mixture in 16-sample chunks until a proof is verified or nsamp samples are used."""
    st = th.stmt(n); lib, c = th.ctx(n, allowed); prompt = T.step_prompt(lib, c, n, st); t0 = time.time()
    seen, good, fails, used, gen, checks, npass_extra = set(), [], [], 0, 0, 0, 0; by = collections.Counter(); byok = collections.Counter(); k = next(SCHED_START)   # rotate the start so short pieces still see 2:2:1
    while used < nsamp and not good and not (halt and halt.is_set()):
        nch = min(2, -(-(nsamp - used) // CH)); fams = [SCHED[(k + j) % len(SCHED)] for j in range(nch)]; k += nch    # up to two chunks at a time
        def go(fam):
            sv = next_server(fam); B._puse.last = None; o = B.prover(sv, prompt, CH); return fam, o, (B._puse.last or {}).get("gen", 0)
        with cf.ThreadPoolExecutor(2) as ex: outs = list(ex.map(go, fams))
        cands = []
        for fam, os_, g_ in outs:
            gen += g_; used += len(os_)
            for o in os_:
                if not o.strip(): continue
                p = B.extract(o, n); by[fam] += 1
                if p is None: continue
                key_ = p.strip()
                if key_ in seen: continue
                seen.add(key_); cands.append((fam, p))
        if not cands: continue
        groups = [list(range(len(cands)))[i:i + BATCH] for i in range(0, len(cands), BATCH)]    # small Lean batches in parallel: one slow
        def chk(g): return g, B.check(dict(name=n, stmt=st), c, [cands[i][1] for i in g])     # candidate no longer stalls the rest
        res = [None] * len(cands)
        with cf.ThreadPoolExecutor(len(groups)) as ex:
            for g, rr in ex.map(chk, groups):
                for i, r_ in zip(g, rr): res[i] = r_
        checks += len(cands)
        if any(w.startswith("INFRA") for _, w in res): return dict(infra=True, why=next(w for _, w in res if w.startswith("INFRA"))[:200])
        for (fam, p), (ok, w) in zip(cands, res):
            if ok: good.append(p.strip()); byok[fam] += 1
            elif w == "not confirmed (enough passes)": npass_extra += 1; byok[fam] += 1
            elif w: fails.append((p, w[:600]))
    good = sorted(set(good), key=len)
    return dict(n=used, npass=len(good) + npass_extra, proofs=good[:3], fails=sorted(fails, key=lambda f: (f[1].count("error"), -len(f[0])))[:2],
                by=dict(by), byok=dict(byok), gen_tokens=gen, checks=checks, secs=round(time.time() - t0))


def practice_round(th, R):
    arm, tid = th.arm, th.tid; done = {y["item"] for y in jl(f"{th.A}/res.jsonl") if y["tid"] == tid and y["round"] == R}
    RS = th.resolve(); allowed = set(RS); jobs = [j for j in open_items(th, R, MAXIT[arm]) if j[0] not in done]
    stop = []; halt = threading.Event(); pre = THM in RS      # halt: stop sampling once some plan resolves (solve check follows)
    def one(job):
        n, ns = job
        if halt.is_set(): return
        try:
            if arm == "loop": r = practice_piece(th, R, n, ns, allowed, halt)
            else:
                lib, c = th.ctx(n, allowed); m = opus_task_b(arm, tid, "practice", dict(name=n, stmt=th.stmt(n)), c, lib, NATT)
                if m.get("budget"): stop.append(m["why"])
                if m.get("budget") and not m["cum"]: return
                r = dict(n=max(1, len(m["att"]) + int(m["ok"])), npass=int(m["ok"]), proofs=[m["proof"]] if m["ok"] else [],
                         fails=[(a["proof"] or "", a["err"][:600]) for a in m["att"]][-2:], **({"infra": True, "why": m["why"][:200]} if m.get("infra") else {}))
        except Exception as e:
            r = dict(n=0, npass=0, proofs=[], fails=[], infra=True, why=f"{type(e).__name__}: {e}"[:200])
        rec = dict(arm=arm, round=R, tid=tid, item=n, alloc=ns, **r)
        W(f"{th.A}/infra.jsonl" if rec.get("infra") else f"{th.A}/res.jsonl", rec)
        if not rec.get("infra"):
            with lock:
                th.REC[n].append(rec)
                for p in rec["proofs"]:
                    if p not in th.PP[n]: th.PP[n].append(p)
                if rec["proofs"] and not pre and THM in th.resolve(): halt.set()
        log(f"{arm} t{tid} r{R} {n[-40:]}: {rec['npass']}/{rec['n']}" + (f" (alloc {ns})" if arm == "loop" else "") + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""))
    t0 = time.time()
    with cf.ThreadPoolExecutor(max(1, min(len(jobs), 8))) as ex: list(ex.map(one, jobs))
    W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase="practice", items=len(jobs), secs=round(time.time() - t0)))
    if stop: raise BudgetStop(stop[0])


def train_hook(arm, R):
    """per-round LoRA on all verified piece proofs (reset from bpc3 each round, mixed with base samples): NOT used in this version."""
    return None


# ---------------------------------------------------------------- one theorem, all rounds
def solve_check(th, R, phase):
    for k in range(3):
        y = th.try_solve()
        if not y.get("infra"): break
        time.sleep(120)
    if not y["solved"]: return False
    why = th.audit(y); s = SPENT[(th.arm, th.tid)]
    rec = dict(arm=th.arm, tid=th.tid, round=R, phase=phase, via=y["via"], sources=y["sources"], audit_ok=not why, audit_why=why,
               solve_tot=s["tot"], solve_out=s["out"], solve_usd=round(s["cost"], 3), src=y["src"])
    W(f"{th.A}/solved.jsonl", rec)
    log(f"{th.arm} t{th.tid} SOLVED r{R} ({phase}) via {y['via']} sources {y['sources']} at {s['tot']} tokens, audit {'ok' if not why else 'FAIL ' + '; '.join(why)[:200]}")
    return not why


def run_theorem(arm, x):
    th = Theorem(arm, x); tid = x["tid"]
    if any(y["tid"] == tid and y.get("audit_ok") for y in jl(f"{th.A}/solved.jsonl")): return
    if any(y["tid"] == tid and y.get("final") for y in jl(f"{th.A}/status.jsonl")): return
    status = dict(arm=arm, tid=tid, final=True, solved=False, stop="rounds")
    try:
        init_plans(th)
        phases = {(y["round"], y["phase"]) for y in jl(f"{th.A}/phases.jsonl") if y["tid"] == tid}
        for R in range(0, ROUNDS + 1):
            if R >= 1 and (R, "coach") not in phases:
                coach_round(th, R); W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase="coach"))
                if solve_check(th, R, "coach"): status.update(solved=True, stop="solved"); break
            if (R, "practice") not in phases:
                practice_round(th, R)
                if solve_check(th, R, "practice"): status.update(solved=True, stop="solved"); break
            train_hook(arm, R)
    except BudgetStop as e:
        status.update(stop="budget", why=str(e)[:200])
        if solve_check(th, -1, "final"): status.update(solved=True, stop="solved")
    status["spent"] = dict(SPENT[(arm, tid)]); W(f"{th.A}/status.jsonl", status)
    log(f"=== {arm} t{tid} {x['name'][:40]}: {status['stop']} solved={status['solved']} tokens {status['spent']['tot']} ${status['spent']['cost']:.2f}")


# ---------------------------------------------------------------- main
SERVERS = {}
def setup_servers():
    import urllib.request
    for fam, ks in FAMILY.items():
        SERVERS[fam] = []
        for k in ks:
            model, port = k.split("@")
            try: ok = any(m["id"] == model for m in json.load(urllib.request.urlopen(f"http://localhost:{port}/v1/models", timeout=10))["data"])
            except Exception: ok = False
            if ok: B.ARMS[k] = dict(url=f"http://localhost:{port}/v1", model=model); SERVERS[fam].append(k)
        if not SERVERS[fam]: print(f"ABORT: no server for {fam}", flush=True); sys.exit(2)
    log("servers: " + ", ".join(f"{f}={len(v)}" for f, v in SERVERS.items()))


def report():
    I_ = {x["tid"]: x for x in json.load(open(f"{D}/items.json"))}; U = collections.defaultdict(lambda: dict(tot=0, out=0, cost=0.0))
    for u in jl(f"{D}/use.jsonl"):
        s = U[(u["arm"], u["tid"])]; s["tot"] += u["ctx"] + u["out"]; s["out"] += u["out"]; s["cost"] += u["cost"]
    rows = []
    for y in jl(f"{D}/retry.jsonl"): rows.append(("retry", y["tid"], y["ok"], y.get("solve_tot"), y["stop"]))
    for arm in ("loop", "self"):
        sol = {y["tid"]: y for y in jl(f"{D}/{arm}/solved.jsonl") if y.get("audit_ok")}
        for y in jl(f"{D}/{arm}/status.jsonl"):
            tid = y["tid"]; cls = "solved" if tid in sol else y["stop"]
            if tid not in sol and y["stop"] != "budget":
                th = Theorem(arm, I_[tid]); RS = th.resolve() if th.tt else {}
                cls = "no_plan_progress" if not th.tt or all(th.progress(p, RS) == 0 for p in th.plans()) else "unproved_piece"
            rows.append((arm, tid, tid in sol, sol[tid]["solve_tot"] if tid in sol else None, cls))
    print(f"{'arm':6s} {'tid':>4s} {'name':42s} {'solved':6s} {'tok@solve':>10s} {'tokens':>9s} {'$':>6s}  why")
    for arm, tid, ok, st, cls in sorted(rows, key=lambda r: (r[0], r[1])):
        s = U[(arm, tid)]; print(f"{arm:6s} {tid:4d} {I_[tid]['name'][:42]:42s} {str(ok):6s} {str(st or '-'):>10s} {s['tot']:9d} {s['cost']:6.2f}  {cls}")
    for arm in ("retry", "loop", "self"):
        rr = [r for r in rows if r[0] == arm]
        if rr: print(f"{arm}: {sum(r[2] for r in rr)}/{len(rr)} solved ({sum(bool(r[2] and r[3] is not None and r[3] <= BUDGET) for r in rr)} with tokens at solve <= {BUDGET}); ${sum(U[(arm, r[1])]['cost'] for r in rr):.2f}; why unsolved: {dict(collections.Counter(r[4] for r in rr if not r[2]))}")
    P = [y for arm in ("loop",) for y in jl(f"{D}/{arm}/res.jsonl")]
    if P:
        ph = [y for y in jl(f"{D}/loop/phases.jsonl") if y.get("phase") == "practice" and "secs" in y]
        print(f"loop executor: {sum(y['n'] for y in P)} samples, {sum(y.get('checks', 0) for y in P)} Lean-checked candidates, "
              f"{sum(y.get('gen_tokens', 0) for y in P) / 1e6:.2f}M generated tokens; practice phases {len(ph)}, mean {sum(y['secs'] for y in ph) / max(1, len(ph)):.0f} s; "
              f"passes by family {dict(sum((collections.Counter(y.get('byok', {})) for y in P), collections.Counter()))} of {dict(sum((collections.Counter(y.get('by', {})) for y in P), collections.Counter()))}")


if __name__ == "__main__":
    load_spent()
    if MODE == "report": report(); sys.exit()
    I_ = items()
    if MODE == "dry":
        x = I_[0]; th = Theorem("dry", x); th.tt = None; th.tt = dict(plans=[], nodes={}, order={}, asm={}, plan_calls=[])
        lib, tp, t, r = tinfo(x); th.add_plan("p0", "ladder", r["steps"], r["assembly"], 0, deps=[s for s, _ in r["steps"]])
        RS = th.resolve(); print("items", [(n, k) for n, k in open_items(th, 0, 15)]); print("blocking", th.blocking(RS, 3))
        pc = plan_code(th, RS); print("plan_code chars", len(pc)); print(pc[-1200:])
        n = r["steps"][0][0]; lib, c = th.ctx(n, set()); print("step prompt chars", len(T.step_prompt(lib, c, n, th.stmt(n))))
        print(report_item(th, n, RS)); sys.exit()
    if MODE == "retry":
        with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(run_retry, [x for x in I_ if x["tid"] not in {y["tid"] for y in jl(f"{D}/retry.jsonl") if not y.get("infra")}]))
        sys.exit()
    if MODE in ("loop", "self"):
        if MODE == "loop": setup_servers()
        log(f"=== {MODE} on {len(I_)} items, budget {BUDGET} tokens, {ROUNDS} rounds, N={N}, plans={NPLANS}")
        with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(lambda x: run_theorem(MODE, x), I_))
        log(f"=== {MODE} DONE"); sys.exit()
    print("unknown mode", MODE); sys.exit(2)
