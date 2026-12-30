"""Adaptive practice protocol v2: PRE-REGISTERED in docs/self_extension/PREREG_ADAPT2.md (30 Dec 2026). Read that first.
Fixed test set: 48 whole theorems that Opus failed in 4 rounds and the fixed-plan pipeline did not solve (12 per set, fewest open
ladder steps first). One shared plan TREE per theorem: the ladder steps, and below each blocking piece the smaller lemmas the coach
split it into (children are inserted right before their parent). Arms on the same theorems:
  P  protocol + general prover (bpc3)            S  protocol + per-theorem specialist (fresh LoRA from bpc3 every round)
  F  fixed plan: bpc3 on the open ladder steps only, as many attempts as P spends on that theorem
  O  Opus alone: 4 more attempts with Lean feedback (8 in total), per-attempt tokens and cost logged
Coach (Opus): per unsolved theorem, up to 3 work items (deepest unproved blocking pieces); for each it reads the prover's exploration
and either (a) proves the item itself or (b) splits it into <= 4 smaller lemmas plus a proof of the item from them.
Modes (NAME = runs/bp/adapt2/NAME):
  select | coach --round R | practice --round R --arm P|S|F --models S@PORT,.. [--spec-ports 8340,..] [--shard i/k]
  solve --round R --arm X | data --round R (specialist training files) | opusalone | barb | noexplore | audit | report"""
import collections, concurrent.futures as cf, hashlib, itertools, json, math, os, re, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
NAME, MODE = sys.argv[1], sys.argv[2]
D = os.path.join(B.ROOT, "runs/bp/adapt2", NAME); os.makedirs(f"{D}/data", exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
N, MAXIT, MAXW, CH = B.arg("--n", 32), 8, 3, 16
R = B.arg("--round", 0); lock = threading.Lock(); RUNS = {}
SETS = ("det1", "det2", "der1", "con1")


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
def ttree(tr, tid): return tr.setdefault(str(tid), {"order": {}, "nodes": {}, "asm": {}})


# ---------------------------------------------------------------- select (the fixed test set)
if MODE == "select":
    out, pre = [], {}
    for run in SETS:
        rd = os.path.join(B.ROOT, "runs/bp", run); Dd = run_data(run)
        surv = {e["key"] for e in jl(f"{rd}/opus_more.jsonl") if e.get("in_sample") and not e["ok"] and not e.get("system_solved")}
        sysd = {y["key"] for f in ("system.jsonl", "system_frozen.jsonl", "system_retr.jsonl") for y in jl(f"{rd}/{f}") if y.get("ok")}
        surv -= sysd                              # solved by the fixed-plan pipeline in a later round (E2's flag is from round 1)
        PV = collections.defaultdict(dict)
        for a in ("app", "frozen", "retr"):
            for k, d in T.solved_steps(rd, all_proofs=True, arm=a).items():
                for nm, (c, ps) in d.items(): PV[k].setdefault(nm, []); PV[k][nm] += [p for p in ps if p not in PV[k][nm]]
        errs = collections.defaultdict(list); tries = collections.Counter()
        for r in jl(f"{rd}/steps.jsonl"):
            if r["key"] in surv and not r["ok"]:
                tries[(r["key"], r["step"])] += r.get("n", 0)
                if r.get("why") and len(errs[(r["key"], r["step"])]) < 2: errs[(r["key"], r["step"])].append(r["why"][:500])
        cand = []
        for k in surv:
            if k not in Dd["L"]: continue
            steps = [n for n, _ in Dd["L"][k]["steps"]]; opn = [n for n in steps if not PV[k].get(n)]
            if opn: cand.append((len(opn), hashlib.md5(k.encode()).hexdigest(), k, steps, opn))
        cand.sort()
        for no, h, k, steps, opn in cand[:12]:
            tid = len(out); rank = lambda p: (bool(re.search(r"\b(exact|apply)\?", p)), B.S.size(p))
            out.append(dict(tid=tid, run=run, key=k, name=Dd["TK"][k]["name"], steps=steps, open=opn,
                            tries={n: tries[(k, n)] for n in opn}, errs={n: errs[(k, n)] for n in opn}))
            pre[str(tid)] = {n: sorted(PV[k][n], key=rank)[:3] for n in steps if PV[k].get(n)}
        print(run, "candidates", len(cand), "picked", min(12, len(cand)), "open steps", [c[0] for c in cand[:12]])
    json.dump(out, open(f"{D}/targets.json", "w"), indent=1); json.dump(pre, open(f"{D}/pre.json", "w"))
    print(len(out), "theorems; md5 of the key list:", hashlib.md5("".join(x["key"] for x in out).encode()).hexdigest()); sys.exit()


# ---------------------------------------------------------------- proofs, resolution, contexts
def stmt_of(x, tr, n):
    for s, st in tinfo(x)[3]["steps"]:
        if s == n: return st
    return ttree(tr, x["tid"])["nodes"][n]["stmt"]


def all_nodes(x, tr):
    """every piece of the plan in file order (children right before their parent; ladder steps in ladder order)."""
    tt = ttree(tr, x["tid"]); return [m for s in x["steps"] for m in tt["order"].get(s, []) + [s]]


def prover_proofs(arms, upto):
    P = collections.defaultdict(list)
    for r in jl(f"{D}/res.jsonl"):
        if r["arm"] in arms and r["round"] <= upto:
            for p in r.get("proofs", []):
                if p not in P[(r["tid"], r["item"])]: P[(r["tid"], r["item"])].append(p)
    return P


def resolve(x, tr, PP, use_tree=True, bad=frozenset()):
    """name -> (source, proof, deps) for every piece that is proved: by the prover (PP), pre-existing (ladder steps), or by one of its
    checked assemblies whose dependencies are all resolved. bad: (name, proof) options that failed in a whole-file check."""
    tid = x["tid"]; tt = ttree(tr, tid); pre = PRE.get(str(tid), {}); RS = {}
    for n in all_nodes(x, tr):
        opts = [("prover", p, []) for p in PP.get((tid, n), [])] + [("pre", p, []) for p in pre.get(n, [])]
        if use_tree: opts += [("opus" if not a["deps"] else "asm", a["proof"], a["deps"]) for a in reversed(tt["asm"].get(n, []))]
        for src, p, deps in opts:
            if (n, p) not in bad and all(d in RS for d in deps): RS[n] = (src, p, deps); break
    return RS


def node_ctx(x, tr, n, allowed=None):
    """(lib, context) for piece n: the file prefix, the earlier ladder steps as facts, and the pieces before n in its step's list
    (only `allowed` ones if given) as facts."""
    lib, tp, t, r = tinfo(x); names = [s for s, _ in r["steps"]]; tt = ttree(tr, x["tid"])
    s = n if n in names else tt["nodes"][n]["step"]; i = names.index(s); lst = tt["order"].get(s, [])
    pre = lst if n == s else lst[:lst.index(n)]; pre = [m for m in pre if allowed is None or m in allowed]
    ctx = tp + ("\n\n" + "\n\n".join(st + " := by\n  sorry" for _, st in r["steps"][:i]) if i else "")
    ctx += ("\n\n" + "\n\n".join(tt["nodes"][m]["stmt"] + " := by\n  sorry" for m in pre) if pre else "")
    return lib, ctx


def solved(arm, upto): return {y["tid"] for y in jl(f"{D}/solved.jsonl") if y["arm"] == arm and y["round"] <= upto and y["solved"]}
def arms_pp(arm): return ("P", "S") if arm == "union" else (arm,)


# ---------------------------------------------------------------- coach (Opus)
COACH = """You are the COACH of a small automated Lean prover (a 7B model) on one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. You failed this theorem on your own in 4 earlier attempts. Instead, a PLAN is being completed piece by piece: a ladder of stepping-stone lemmas plus a proof of the theorem from them. The prover writes SHORT proofs well (`simp`, `rw`, `exact`, `apply`, `constructor`, `linarith`, `nlinarith`, `omega`, `ring`, `field_simp`, `positivity`, `aesop`, a named lemma) but cannot plan; every round it attempts every open piece {n} times, and Lean checks everything.

Below is the plan so far as Lean code. Every piece is marked PROVED or NOT PROVED. A piece with smaller lemmas listed right before it, marked "proof from its lemmas checked", becomes proved as soon as those lemmas are proved.

The WORK ITEMS after the code are the deepest unproved pieces that block the plan. For each one, read the prover's exploration (its attempts with Lean's errors, and what it proved nearby), then do ONE of:
(a) PROVE it yourself: if the exploration and the proved pieces show you a way, write the item with a complete proof.
(b) SPLIT it: write at most 4 NEW smaller lemmas named `<item>_r{R}_1`, `<item>_r{R}_2`, ... (where <item> is the item's name), each followed by `:= by sorry`, then the item with its statement unchanged and a complete proof that uses them. Each new lemma must be TRUE, stated with every hypothesis it needs, and clearly easier than the item (never a restatement or generalisation of it); aim for lemmas the prover can do in a few lines, guided by where its attempts fail.
New lemmas are inserted right before the item, so everything before the item is in scope (same `variable`s, `open`s, namespaces).

Output, for each work item in the order given: a line `### ITEM <name>` followed by exactly one ```lean4 code block. Use only names that exist. No `sorry` except as the proofs of new lemmas in (b); no `admit`, `native_decide` or new axioms."""


def plan_code(x, tr, RS):
    lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); s = []
    mark = lambda n: "PROVED" if n in RS else ("NOT PROVED (proof from its lemmas checked)" if tt["asm"].get(n) and any(a["deps"] for a in tt["asm"][n]) else "NOT PROVED")
    for st_name, st in r["steps"]:
        for m in tt["order"].get(st_name, []): s.append(f"{tt['nodes'][m]['stmt']} := by sorry  -- {mark(m)}")
        s.append(f"{st} := by sorry  -- {mark(st_name)}")
    s.append(f"{t['stmt']} :={r['assembly'].rstrip()[:3000]}")
    return lib[-4000:] + tp[-14000:] + "\n\n" + "\n\n".join(s)


def exploration(x, tr, n, RS, PPu):
    tid = x["tid"]; recs = [y for y in jl(f"{D}/res.jsonl") if y["tid"] == tid and y["item"] == n and y["arm"] in ("P", "S")]
    tries = sum(y["n"] for y in recs) + x.get("tries", {}).get(n, 0); ok = sum(y["npass"] for y in recs)
    out = [f"Exploration for `{n}`: {ok}/{tries} prover attempts passed so far."]
    fs = [f for y in recs for f in y.get("fails", [])][-2:]
    for p, e in fs: out.append(f"A failed prover attempt:\n```lean4\n{p[:1500]}\n```\nLean: {e[:600]}")
    if not fs and x.get("errs", {}).get(n): out.append("Lean's errors on earlier prover attempts: " + " | ".join(e[:400] for e in x["errs"][n]))
    tt = ttree(tr, tid); s = n if n in x["steps"] else tt["nodes"][n]["step"]
    near = [m for m in tt["order"].get(s, []) + [s] if m in RS and RS[m][0] == "prover" and m != n][-4:]
    for m in near: out.append(f"The prover proved `{m}` with:\n```lean4\n{RS[m][1].strip()[:600]}\n```")
    return "\n".join(out)


def work_items(x, tr, RS):
    tt = ttree(tr, x["tid"]); items = []
    def deepest(n, seen):
        if n in seen: return []
        seen.add(n); ent = tt["asm"].get(n, [])
        if not ent: return [n]
        unres = [d for d in ent[-1]["deps"] if d not in RS]
        return [n] if not unres else [m for d in unres for m in deepest(d, seen)]
    for s in x["steps"]:
        if s not in RS: items += [m for m in deepest(s, set()) if m not in items]
    return items[:MAXW]


def check_item(x, tr, n, block, prefix):
    """-> (kind, proof, new lemmas, deps, error). Compiles ctx (every earlier piece as a fact) + new lemmas (sorry) + item := proof."""
    lem, proof = [], None
    for b in B.blocks(block):
        sd = B.split_decl(b)
        if not sd: continue
        m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
        if not m: continue
        if T.short(m.group(1)) == T.short(n): proof = sd[2]
        elif T.short(m.group(1)).startswith(prefix): lem.append(dict(name=T.short(m.group(1)), stmt=(sd[0] + sd[1]).rstrip()))
    lem = lem[:4]
    if proof is None: return None, None, [], [], "no proof of the item in the block"
    if B.S.BANNED.search(B.S.strip_comments(proof)): return None, None, [], [], "banned keyword in the item's proof"
    lib, ctx = node_ctx(x, tr, n); st = stmt_of(x, tr, n)
    for attempt in range(2):
        head = ctx + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
        for l in lem:
            blk = l["stmt"] + " := by\n  sorry\n\n"; ranges.append((l["name"], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        a0 = line; src += st + " :=" + proof.rstrip() + "\n"
        rc, o = B.lean(src)
        if o == "error: timeout" or o.startswith("error: ssh"): return None, None, [], [], "INFRA"
        errs = T.errors_after(o, head.count("\n") + 1)
        if rc != 0 and not errs: return None, None, [], [], "INFRA lean exited without errors"
        bad = {nm for nm, a, b in ranges if any(a <= l_ <= b for l_, _ in errs)}
        ae = [e for l_, e in errs if l_ >= a0]
        sor = any(int(m.group(1)) >= a0 for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o))
        if bad and not ae and attempt == 0: lem = [l for l in lem if l["name"] not in bad]; continue
        if ae or sor or bad:
            return None, None, [], [], "; ".join([e.split(": error", 1)[-1][:300] for e in ae[:3]] + (["the item's proof is incomplete (sorry)"] if sor else []) +
                                                [f"lemma {nm} does not compile" for nm in bad])
        tt = ttree(tr, x["tid"]); s = n if n in x["steps"] else tt["nodes"][n]["step"]; lst = tt["order"].get(s, [])
        earlier = lst if n == s else lst[:lst.index(n)]
        deps = [m for m in earlier + [l["name"] for l in lem] if re.search(r"(?<![\w.])" + re.escape(m) + r"(?![\w'])", proof)]
        return ("split" if lem else "prove"), proof, lem, deps, ""
    return None, None, [], [], "lemmas do not compile"


if MODE == "coach":
    tr = tree(); TG = targets(); done = {y["tid"] for y in jl(f"{D}/coach.jsonl") if y["round"] == R and not y.get("infra")}
    PPu = prover_proofs(("P", "S"), R - 1); solvedP, solvedS = solved("P", R - 1), solved("S", R - 1)
    def one(x):
        tid = x["tid"]
        if tid in done or (tid in solvedP and tid in solvedS): return
        with lock: RS = resolve(x, tr, PPu); items = work_items(x, tr, RS)
        if not items: return
        prompt = (COACH.replace("{n}", str(N)).replace("{R}", str(R)) + "\n\n```lean4\n" + plan_code(x, tr, RS) + "\n```\n\nWORK ITEMS:\n" +
                  "\n\n".join(f"{k + 1}. `{n}`\n" + exploration(x, tr, n, RS, PPu) for k, n in enumerate(items)))
        os.makedirs(f"{D}/prompts", exist_ok=True)       # kept for the no-exploration control (same plan, exploration removed)
        json.dump(dict(head=COACH.replace("{n}", str(N)).replace("{R}", str(R)), plan=plan_code(x, tr, RS),
                       expl={n: exploration(x, tr, n, RS, PPu) for n in items}), open(f"{D}/prompts/c{R}_{tid}.json", "w"))
        rec = dict(tid=tid, round=R, items=items, use=[], results={}); todo = list(items); hist = ""
        for call in range(2):
            B._ouse.last = None; o = B.opus(prompt + hist); rec["use"].append(B._ouse.last)
            secs = {m.group(1).strip("` "): m.group(2) for m in re.finditer(r"###\s*ITEM\s+(\S+)\s*\n(.*?)(?=###\s*ITEM|\Z)", o or "", re.S)}
            errs = {}
            for n in todo:
                sec = next((v for k_, v in secs.items() if T.short(k_) == T.short(n)), None)
                cbs = re.findall(r"```lean4?\n(.*?)```", sec or "", re.S)
                if not cbs: errs[n] = "no ```lean4 block under `### ITEM " + n + "`"; continue
                kind, proof, lem, deps, err = check_item(x, tr, n, cbs[-1], f"{T.short(n)}_r{R}_")
                if err.startswith("INFRA"): rec["infra"] = True; break
                if err: errs[n] = err; continue
                with lock:
                    tt = ttree(tr, tid); s = n if n in x["steps"] else tt["nodes"][n]["step"]; lst = tt["order"].setdefault(s, [])
                    for l in lem:
                        if l["name"] in tt["nodes"]: continue
                        d0 = 0 if n in x["steps"] else tt["nodes"][n]["depth"]
                        tt["nodes"][l["name"]] = dict(stmt=l["stmt"], parent=n, step=s, round=R, depth=d0 + 1)
                        lst.insert(len(lst) if n == s else lst.index(n), l["name"])
                    tt["asm"].setdefault(n, []).append(dict(round=R, proof=proof, deps=deps, kind=kind))
                save_tree(tr); rec["results"][n] = dict(kind=kind, n_lemmas=len(lem), deps=deps)
            if rec.get("infra") or not errs or call == 1:
                for n, e in errs.items(): rec["results"][n] = dict(kind="failed", err=e[:400])
                break
            todo = list(errs)
            hist = "\n\nYour answer:\n" + (o or "")[-8000:] + "\n\nThese items did not compile:\n" + "\n".join(f"- `{n}`: {e[:500]}" for n, e in errs.items()) + \
                   "\nFix them. Output only these items, same format (`### ITEM <name>` + one ```lean4 block each)."
        W("coach.jsonl", rec)
        print(f"coach r{R} t{tid} {x['name'][:40]}: " + ", ".join(f"{n[-24:]}={v['kind']}" for n, v in rec["results"].items()) + (" INFRA" if rec.get("infra") else ""), flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 10)) as ex: list(ex.map(one, TG))
    print("COACH DONE", R, flush=True); sys.exit()


# ---------------------------------------------------------------- practice
def items_for(arm, x, tr, upto):
    tid = x["tid"]
    if tid in solved(arm, upto): return []
    if arm == "F":
        RS = resolve(x, tr, prover_proofs(("F",), upto), use_tree=False); return [s for s in x["steps"] if s not in RS]
    RS = resolve(x, tr, prover_proofs((arm,), upto)); tt = ttree(tr, tid)
    cand = [n for n in all_nodes(x, tr) if n not in RS]
    key = lambda n: (-(tt["nodes"][n]["depth"] if n in tt["nodes"] else 0), -(tt["nodes"][n]["round"] if n in tt["nodes"] else 0))
    return sorted(cand, key=key)[:MAXIT]


if MODE == "practice":
    arm = B.arg("--arm", "P"); tr = tree(); TG = targets()
    if B.arg("--shard", ""):
        si, sn = B.arg("--shard", "").split("/"); TG = [x for x in TG if x["tid"] % int(sn) == int(si)]
    servers = []
    for m in B.arg("--models", "").split(","):
        served, port = m.split("@"); B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=served); servers.append(m)
    spec = {}                                   # S: tid -> list of ARMS keys serving that theorem's specialist (or bpc3 there)
    if arm == "S":
        ports = B.arg("--spec-ports", "8340,8341,8342,8343").split(","); import urllib.request
        have = set()
        for p in ports:
            try: have |= {m["id"] for m in json.load(urllib.request.urlopen(f"http://localhost:{p}/v1/models", timeout=20))["data"]}
            except Exception as e: print("ABORT: specialist server", p, e, flush=True); sys.exit(2)
        for x in TG:
            nm = f"S{x['tid']}_{R - 1}"; mdl = nm if nm in have else "bpc3"; spec[x["tid"]] = []
            for p in ports:
                k = f"{mdl}@{p}"; B.ARMS[k] = dict(url=f"http://localhost:{p}/v1", model=mdl); spec[x["tid"]].append(k)
    for sv in servers:
        if not T.served(sv): print(f"ABORT: {sv} not served", flush=True); sys.exit(2)
    rr = itertools.cycle(servers); rrl = threading.Lock(); rrs = collections.defaultdict(itertools.count)
    doneR = {(y["tid"], y["item"]) for y in jl(f"{D}/res.jsonl") if y["arm"] == arm and y["round"] == R}
    allowedRS = {x["tid"]: (resolve(x, tr, prover_proofs((arm,), R - 1), use_tree=(arm != "F"))) for x in TG}
    nP = {x["tid"]: N * len(items_for("P", x, tr, R - 1)) for x in TG} if arm == "F" else {}
    kF = {x["tid"]: max(1, len(items_for("F", x, tr, R - 1))) for x in TG} if arm == "F" else {}

    def one(job):
        x, item = job; tid = x["tid"]
        if (tid, item) in doneR: return
        t0 = time.time()
        try:
            st = stmt_of(x, tr, item); allowed = set(allowedRS[tid]) if arm != "F" else set()
            lib, ctx = node_ctx(x, tr, item, allowed); prompt = T.step_prompt(lib, ctx, item, st)
            if arm == "F":
                n = max(CH, int(round(nP[tid] / kF[tid] / CH)) * CH)
            else: n = N
            jobs = [CH] * (n // CH)
            def go(kk):
                if arm == "S":
                    ks = spec[tid]; sv = ks[next(rrs[tid]) % len(ks)]
                else:
                    with rrl: sv = next(rr)
                return B.prover(sv, prompt, kk)
            outs = []
            with cf.ThreadPoolExecutor(len(jobs)) as ex:
                for o in ex.map(go, jobs): outs += o
            if not any(o.strip() for o in outs): raise RuntimeError("INFRA: no prover output")
            cands = [B.extract(o, item) for o in outs]
            uniq = list(dict.fromkeys((p or "").strip() for p in cands)); chunks = [uniq[i:i + CH] for i in range(0, len(uniq), CH)]
            with cf.ThreadPoolExecutor(max(1, len(chunks))) as ex:
                res = list(ex.map(lambda ch: B.check(dict(name=item, stmt=st), ctx, [p or None for p in ch]), chunks))
            if any(w.startswith("INFRA") for r_ in res for _, w in r_): raise RuntimeError("INFRA: " + next(w for r_ in res for _, w in r_ if w.startswith("INFRA"))[:150])
            U = dict(zip(uniq, (v for r_ in res for v in r_))); flat = [U[(p or "").strip()] for p in cands]
            good = sorted({cands[j].strip() for j, (ok, _) in enumerate(flat) if ok}, key=len)
            npass = sum(bool(ok or w == "not confirmed (enough passes)") for ok, w in flat)
            fails = [(cands[j] or "", w[:600]) for j, (ok, w) in enumerate(flat) if not ok and cands[j]][:2]
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=len(cands), npass=npass, proofs=good[:3], fails=fails,
                       model=(spec[tid][0].split("@")[0] if arm == "S" else "bpc3"), secs=round(time.time() - t0))
        except Exception as e:
            rec = dict(arm=arm, round=R, tid=tid, item=item, n=0, npass=0, proofs=[], fails=[], infra=True, why=str(e)[:200])
        W("infra.jsonl" if rec.get("infra") else "res.jsonl", rec)
        print(f"{arm} r{R} t{tid} {item[-44:]}: {rec['npass']}/{rec['n']}" + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""), flush=True)

    jobs = [(x, it) for x in TG for it in items_for(arm, x, tr, R - 1)]
    print(f"practice {arm} r{R}: {len(jobs)} items over {len(TG)} theorems", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs))
    print("PRACTICE DONE", arm, R, flush=True); sys.exit()


# ---------------------------------------------------------------- solve (whole theorem compiles from resolved pieces)
def build_src(x, tr, RS):
    lib, tp, t, r = tinfo(x); tt = ttree(tr, x["tid"]); need = set()
    def mark(n):
        if n in need: return
        need.add(n)
        for d in RS[n][2]: mark(d)
    for s in x["steps"]: mark(s)
    head = tp + "\n\n"; line = head.count("\n") + 1; src = head; ranges = []
    for n in all_nodes(x, tr):
        if n not in need: continue
        blk = stmt_of(x, tr, n) + " :=" + RS[n][1].rstrip() + "\n\n"; ranges.append((n, RS[n][1], line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
    src += t["stmt"] + " :=" + r["assembly"].rstrip() + "\n"
    return head, src, ranges, line


def try_solve(arm, x, tr, upto):
    PP = prover_proofs(arms_pp(arm), upto); bad = set()
    for it in range(6):
        RS = resolve(x, tr, PP, use_tree=(arm != "F"), bad=frozenset(bad))
        if any(s not in RS for s in x["steps"]): return dict(solved=False, left=[s for s in x["steps"] if s not in RS])
        head, src, ranges, a0 = build_src(x, tr, RS)
        rc, o = B.lean(src); first = head.count("\n") + 1; errs = T.errors_after(o, first)
        if o == "error: timeout" or o.startswith("error: ssh"): return dict(solved=False, infra=True)
        sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        if rc == 0 and not errs and not sor and not o.startswith("error:"):
            src_count = collections.Counter(RS[n][0] for n, _, _, _ in ranges)
            return dict(solved=True, src=src[len(head) - 1:][-40000:], sources=dict(src_count))
        badn = [(n, p) for n, p, a, b in ranges if any(a <= l_ <= b for l_, _ in errs) or any(a <= int(m.group(1)) <= b for m in sor)]
        if not badn: return dict(solved=False, why=(errs[0][1][:300] if errs else o[-200:]))
        bad |= set(badn)
    return dict(solved=False, why="gave up after 6 repairs")


if MODE == "solve":
    arm = B.arg("--arm", "P"); tr = tree(); prev = solved(arm, R - 1)
    def one(x):
        if x["tid"] in prev: return
        r = try_solve(arm, x, tr, R); W("solved.jsonl", dict(arm=arm, round=R, tid=x["tid"], **r))
        if r["solved"]: print(f"SOLVED {arm} r{R} t{x['tid']} {x['name']} sources {r['sources']}", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, targets()))
    print(f"solve {arm} r{R}: {len(solved(arm, R))} theorems solved so far", flush=True); sys.exit()


# ---------------------------------------------------------------- specialist training data (one file per unsolved theorem)
if MODE == "data":
    tr = tree(); PPu = prover_proofs(("P", "S"), R); done = solved("S", R); files = []
    for x in targets():
        tid = x["tid"]
        if tid in done: continue
        RSu = resolve(x, tr, PPu); lib, tp, t, r = tinfo(x); out = []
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


# ---------------------------------------------------------------- O: Opus alone, 4 more attempts (E8 (a) procedure)
if MODE == "opusalone":
    done = {y["tid"] for y in jl(f"{D}/opusalone.jsonl") if not y.get("infra")}
    def one(x):
        if x["tid"] in done: return
        Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]; prefix, lib = B.context(t, Dd["tasks"], Dd["order"])
        try: m = B.opus_task(t, prefix, lib, 4)
        except Exception as e: m = dict(ok=False, why=f"INFRA EXC {e}")
        rec = dict(tid=x["tid"], ok=bool(m.get("ok")), rounds=m.get("rounds"), proof=m.get("proof"), use=m.get("use"), why=str(m.get("why", ""))[:300])
        if str(m.get("why", "")).startswith(("INFRA", "EXC")): rec["infra"] = True
        W("opusalone.jsonl", rec); print("opusalone", x["tid"], x["name"], rec["ok"], rec["rounds"], flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, targets()))
    sys.exit()


# ---------------------------------------------------------------- strict audit of every solve (independent of `solve`)
def decls_of(src):
    ds = [B.split_decl(b) for b in B.blocks(src.strip("\n")) if B.split_decl(b)]
    return [(re.search(r"(?:theorem|lemma)\s+(\S+)", d[0]).group(1), d) for d in ds]
nz = lambda q: re.sub(r"\s+", " ", re.sub(r"/--.*?-/", "", q, flags=re.S)).strip()


def real_head(x):
    Dd = run_data(x["run"]); t = Dd["TK"][x["key"]]
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
    return (real[:m.start()] if m else real) + "\n\n"


def compile_check(head, src, names):
    """-> list of problems: compile errors, sorry warnings, non-standard axioms (incl. sorryAx) of any declaration in names."""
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
        if names[-1] != t["name"] or nz(dl[-1][1][0] + dl[-1][1][1]) != nz(t["stmt"]): why.append("theorem statement differs")
        for n_, d in dl[:-1]:
            want = L.get(n_) or tt["nodes"].get(n_, {}).get("stmt")
            if want is None: why.append(f"unknown declaration {n_}")
            elif nz(d[0] + d[1]) != nz(want): why.append(f"{n_} statement differs")
        missing = [s_ for s_ in x["steps"] if s_ not in names]
        if missing: why.append(f"ladder steps missing {missing}")
        if B.S.BANNED.search(B.S.strip_comments(y["src"])): why.append("banned token")
        why += compile_check(real_head(x), y["src"], names)
        rec = dict(arm=y["arm"], tid=y["tid"], round=y["round"], ok=not why, why=why)
        if any(w.startswith("INFRA") for w in why): rec["infra"] = True
        W("audit.jsonl", rec); print("AUDIT", y["arm"], y["tid"], x["name"], "ok" if not why else "FAIL " + "; ".join(why)[:300], flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex: list(ex.map(one, jobs.values()))
    sys.exit()


# ---------------------------------------------------------------- bar B: Opus proves every prover-found piece of the winning tree
if MODE == "barb":
    tr = tree(); TG = {x["tid"]: x for x in targets()}; done = {y["tid"] for y in jl(f"{D}/barb.jsonl") if not y.get("infra")}
    win = {}
    for y in jl(f"{D}/solved.jsonl"):            # the first protocol solve of each theorem (P before S in the same round)
        if y["solved"] and y["arm"] in ("P", "S") and y["tid"] not in done:
            if y["tid"] not in win or (y["round"], y["arm"]) < (win[y["tid"]]["round"], win[y["tid"]]["arm"]): win[y["tid"]] = y
    def one(y):
        x = TG[y["tid"]]; tid = x["tid"]; lib, tp, t, r = tinfo(x); PP = prover_proofs((y["arm"],), y["round"]); pre = PRE.get(str(tid), {})
        dl = decls_of(y["src"]); rec = dict(tid=tid, arm=y["arm"], round=y["round"], pieces=[], use=[])
        prover_found = [n_ for n_, d in dl[:-1] if d[2].strip() in [p.strip() for p in PP.get((tid, n_), []) + pre.get(n_, [])]]
        rec["n_prover_pieces"] = len(prover_found); prf = {}
        for n_ in prover_found:
            st = stmt_of(x, tr, n_); _, ctx = node_ctx(x, tr, n_)
            m = B.opus_task(dict(name=n_, stmt=st), ctx, lib, 2); rec["use"] += m.get("use") or []
            rec["pieces"].append(dict(name=n_, ok=bool(m.get("ok")), rounds=m.get("rounds")))
            if str(m.get("why", "")).startswith("INFRA"): rec["infra"] = True; break
            if not m.get("ok"): break
            prf[n_] = m["proof"]
        rec["opus_pieces"] = f"{len(prf)}/{len(prover_found)}"
        if len(prf) == len(prover_found) and not rec.get("infra"):
            src = "\n\n".join(d[0] + d[1] + " :=" + (prf[n_] if n_ in prf else d[2]).rstrip() for n_, d in dl) + "\n"
            why = compile_check(tp + "\n\n", src, [n_ for n_, _ in dl]); rec["barB"] = not why; rec["why"] = why[:3]
        else: rec["barB"] = False
        W("barb.jsonl", rec); print("BARB", tid, x["name"], rec["opus_pieces"], "barB" if rec["barB"] else "not barB", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, win.values()))
    sys.exit()


# ---------------------------------------------------------------- exploration control: the same coach prompt without the exploration
if MODE == "noexplore":
    tr = tree(); TG = {x["tid"]: x for x in targets()}; done = {(y["round"], y["tid"], y["item"]) for y in jl(f"{D}/noexplore.jsonl") if not y.get("infra")}
    jobs = [(c["round"], c["tid"], n_) for c in jl(f"{D}/coach.jsonl") for n_, v in c["results"].items()
            if v["kind"] == "prove" and os.path.exists(f"{D}/prompts/c{c['round']}_{c['tid']}.json") and (c["round"], c["tid"], n_) not in done]
    def one(job):
        Rr, tid, n_ = job; x = TG[tid]; P_ = json.load(open(f"{D}/prompts/c{Rr}_{tid}.json"))
        prompt = P_["head"] + "\n\n```lean4\n" + P_["plan"] + "\n```\n\nWORK ITEMS:\n\n1. `" + n_ + "`\n(no exploration shown)"
        rec = dict(round=Rr, tid=tid, item=n_, use=[]); hist = ""
        for call in range(2):
            B._ouse.last = None; o = B.opus(prompt + hist); rec["use"].append(B._ouse.last)
            cbs = re.findall(r"```lean4?\n(.*?)```", o or "", re.S)
            kind, proof, lem, deps, err = check_item(x, tr, n_, cbs[-1], f"{T.short(n_)}_r{Rr}_") if cbs else (None, None, [], [], "no ```lean4 block")
            if err.startswith("INFRA"): rec["infra"] = True; break
            rec["kind"] = kind or "failed"; rec["err"] = err[:300]
            if kind or call == 1: break
            hist = "\n\nYour answer:\n" + (o or "")[-8000:] + f"\n\nThis did not compile:\n- `{n_}`: {err[:500]}\nFix it. Same format."
        rec["proved"] = rec.get("kind") == "prove"
        W("noexplore.jsonl", rec); print("NOEXPLORE", Rr, tid, n_, rec.get("kind"), flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(one, jobs))
    sys.exit()


# ---------------------------------------------------------------- report
if MODE == "report":
    TG = targets(); NM = {x["tid"]: x["name"] for x in TG}; S_ = jl(f"{D}/solved.jsonl"); rounds = sorted({y["round"] for y in S_}) or [0]; last = rounds[-1]
    first = {}                                   # (arm, tid) -> first solving record
    for y in S_:
        if y["solved"] and (y["arm"], y["tid"]) not in first: first[(y["arm"], y["tid"])] = y
    sol = {a: {r_: {t for (a_, t), y in first.items() if a_ == a and y["round"] <= r_} for r_ in rounds} for a in ("P", "S", "F")}
    sol["P|S"] = {r_: sol["P"][r_] | sol["S"][r_] for r_ in rounds}
    O = {y["tid"]: y for y in jl(f"{D}/opusalone.jsonl") if not y.get("infra")}; Os = {t for t, y in O.items() if y["ok"]}
    print(f"{len(TG)} theorems; rounds {rounds}; Opus alone (4 more attempts, 8 in total) done on {len(O)}: solved {len(Os)}\n")
    print("| arm | " + " | ".join(f"by round {r_}" for r_ in rounds) + " |\n|---|" + "---|" * len(rounds))
    for a in ("P", "S", "P|S", "F"): print(f"| {a} | " + " | ".join(str(len(sol[a][r_])) for r_ in rounds) + " |")
    print(f"| O | {len(Os)} (after its 4 attempts) |\n")
    def sign(b, c):
        n = b + c; k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    for a, b in (("P", "O"), ("S", "O"), ("P|S", "O"), ("P", "F"), ("S", "P")):
        A_ = sol[a][last]; B_ = Os if b == "O" else sol[b][last]
        print(f"{a} vs {b}: only {a} {len(A_ - B_)}, only {b} {len(B_ - A_)}, both {len(A_ & B_)} (sign test p = {sign(len(A_ - B_), len(B_ - A_)):.3f})")
    print("\nEvery protocol or fixed-plan solve (pieces by source: prover = found in this run, pre = found by the prover before this run, opus = proved by the coach, asm = coach's proof from lemmas):")
    for (a, t), y in sorted(first.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        print(f"  t{t} {NM[t]}: {a} round {y['round']}, sources {y.get('sources')}; Opus alone {'SOLVED' if t in Os else 'failed'}")
    beyond = sorted(t for t in sol["P|S"][last] if t in O and not O[t]["ok"])
    print("\nBEYOND OPUS ALONE WITH 8 ATTEMPTS (solved by P or S; O failed):", [f"t{t} {NM[t]}" for t in beyond])
    print("  of which the prover found a piece in this run:", [f"t{t}" for t in beyond if any((first.get((a, t)) or {}).get("sources", {}).get("prover") for a in ("P", "S"))])
    # ---- cost: Opus dollars and tokens, protocol (coach) vs O; the curve of solves against cumulative dollars
    C = jl(f"{D}/coach.jsonl"); cu = lambda recs, k: sum(u[k] for c in recs for u in c["use"] if u)
    print("\n| round | coach $ (cumulative) | coach output tokens (cum.) | coach context tokens (cum.) | solved by P or S |\n|---|---|---|---|---|")
    for r_ in rounds:
        cr = [c for c in C if c["round"] <= r_]
        print(f"| {r_} | {cu(cr, 'cost'):.2f} | {cu(cr, 'out') // 1000}k | {cu(cr, 'ctx') // 1000}k | {len(sol['P|S'][r_])} |")
    print("\n| O attempt | O $ (cumulative) | O output tokens (cum.) | O context tokens (cum.) | solved by O |\n|---|---|---|---|---|")
    for k in range(1, 5):
        us = [u for y in O.values() for u in (y.get("use") or [])[:k] if u]
        print(f"| {k} | {sum(u['cost'] for u in us):.2f} | {sum(u['out'] for u in us) // 1000}k | {sum(u['ctx'] for u in us) // 1000}k | {sum(1 for y in O.values() if y['ok'] and (y.get('rounds') or 9) <= k)} |")
    cc, oc = cu(C, "cost"), sum(u["cost"] for y in O.values() for u in (y.get("use") or []) if u)
    co, oo = cu(C, "out"), sum(u["out"] for y in O.values() for u in (y.get("use") or []) if u)
    nps = len(sol["P|S"][last])
    print(f"\nOpus per solve: protocol ${cc / max(nps, 1):.2f} and {co / max(nps, 1) / 1000:.0f}k output tokens ({nps} solves, ${cc:.2f}); "
          f"O ${oc / max(len(Os), 1):.2f} and {oo / max(len(Os), 1) / 1000:.0f}k output tokens ({len(Os)} solves, ${oc:.2f})")
    kinds = collections.Counter((c["round"], v["kind"]) for c in C for v in c["results"].values())
    print("coach item outcomes by round:", {r_: {k_: n_ for (rr, k_), n_ in kinds.items() if rr == r_} for r_ in rounds})
    # ---- prover work
    RR = jl(f"{D}/res.jsonl")
    print("\n| arm | round | items | items proved | attempts |\n|---|---|---|---|---|")
    for a in ("P", "S", "F"):
        for r_ in rounds:
            x_ = [r for r in RR if r["arm"] == a and r["round"] == r_]
            print(f"| {a} | {r_} | {len(x_)} | {sum(bool(r['proofs']) for r in x_)} | {sum(r['n'] for r in x_)} |")
    print(f"infrastructure failures (retried once): {len(jl(f'{D}/infra.jsonl'))}")
    # ---- controls
    A_ = jl(f"{D}/audit.jsonl"); print(f"\nstrict audit: {sum(a['ok'] for a in A_)}/{len(A_)} pass" + "".join(f"\n  FAIL {a['arm']} t{a['tid']}: {a['why']}" for a in A_ if not a["ok"]))
    for b in jl(f"{D}/barb.jsonl"): print(f"bar B t{b['tid']} ({b['arm']} r{b['round']}): Opus proved {b['opus_pieces']} prover-found pieces; tree compiles with them: {b['barB']}; ${sum(u['cost'] for u in b['use'] if u):.2f}")
    NE = jl(f"{D}/noexplore.jsonl")
    if NE: print(f"exploration control: of {len(NE)} items Opus proved after reading the exploration, it proves {sum(n['proved'] for n in NE)} without it")
    sys.exit()
