"""Track B practice protocol on outside problems that Opus failed in 8 attempts (bar A8).

Per problem X, a plan TREE (as in v3, simplified): Opus (the coach) writes lemmas + a proof of X from them + PRACTICE problems;
the prover attempts every open piece; it is LoRA-trained on its own verified proofs (practice problems and pieces) and retries;
Opus reads the prover's exploration (attempts + Lean errors) and re-plans the blocking pieces (prove / split / new practice).
Pieces live in one global order per problem: new lemmas are inserted right before the piece they serve, and every earlier piece is
in scope (as a `sorry` fact) for a piece's proof. A proof's dependencies are the earlier piece names it mentions.

    python3 hunt_B_practice.py coach  R --keys FILE        (round R: plan (R=1) or re-plan)
    python3 hunt_B_practice.py sample R ARM --keys FILE --servers m@port,... [--n 64] [--np 32]
           ARM = base (untrained) or tr (adapter of round R: model name <safe>_r<R> on the LoRA server)
    python3 hunt_B_practice.py data   R --keys FILE        (training data of round R -> runs/bp/hunt/B/practice/data_rR/)
    python3 hunt_B_practice.py selfsample R --keys FILE   (CONTROL b: Opus attempts replace the prover's; HB_PRACTICE_DIR=.../practice_S)
    python3 hunt_B_practice.py status [--keys FILE]
State: runs/bp/hunt/B/practice/<safe key>.json ; samples: practice/samples.jsonl ; Opus usage inside the state ("opus").
"""
import concurrent.futures as cf, json, os, re, sys, threading, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B
from flatten import blocks

D = os.environ.get("HB_PRACTICE_DIR", os.path.join(HC.OUT, "practice")); os.makedirs(D, exist_ok=True)
SAMPLES = os.path.join(D, "samples.jsonl")
P = {p["key"]: p for p in HC.load_problems()}
lock = threading.Lock()
os.environ.setdefault("OPUS_EFFORT", "high")


def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
def safe(k): return re.sub(r"[^A-Za-z0-9_]", "_", k)
def spath(k): return os.path.join(D, safe(k) + ".json")
def load(k): return json.load(open(spath(k)))
def save(st):
    with open(spath(st["key"]) + ".new", "w") as f: json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(spath(st["key"]) + ".new", spath(st["key"]))


def new_state(k):
    p = P[k]
    return dict(key=k, root=p["name"], prefix=p["prefix"], order=[p["name"]],
                nodes={p["name"]: dict(stmt=p["stmt"], kind="target", round=0, proofs=[])}, practice={}, opus=[], log=[])


def mentions(text, names): return sorted(n for n in names if re.search(r"(?<![\w.'])" + re.escape(n) + r"(?![\w'])", text or ""))


def ctx(st, n):
    """prefix + every piece before n in the global order, as sorry facts (practice problems: the prefix only)."""
    if n in st["practice"]: return st["prefix"]
    i = st["order"].index(n)
    return st["prefix"] + "".join("\n\n" + st["nodes"][m]["stmt"] + " := by\n  sorry" for m in st["order"][:i])


def proved_set(st):
    """pieces proved: some recorded proof whose mentioned earlier pieces are all proved (in order, so one pass suffices)."""
    S = set()
    for n in st["order"]:
        for pr in st["nodes"][n]["proofs"]:
            if all(d in S for d in pr["deps"]): S.add(n); break
    return S


def blockers(st, cap=4):
    """deepest unproved pieces that block the root: follow the newest split proof (an Opus proof with deps) of each unproved piece."""
    S = proved_set(st); out = []
    def go(n, seen):
        if n in S or n in seen: return
        seen.add(n)
        splits = [pr for pr in st["nodes"][n]["proofs"] if pr["deps"]]
        if not splits: out.append(n) if n not in out else None; return
        for d in splits[-1]["deps"]: go(d, seen)
    go(st["root"], set())
    return out[:cap]


def add_proof(st, n, proof, by, rnd):
    deps = mentions(proof, st["order"][:st["order"].index(n)])
    key = re.sub(r"\s+", " ", proof).strip()
    if any(re.sub(r"\s+", " ", q["proof"]).strip() == key for q in st["nodes"][n]["proofs"]): return
    st["nodes"][n]["proofs"].append(dict(proof=proof, deps=deps, by=by, round=rnd))


def plan_code(st):
    S = proved_set(st); s = []
    for n in st["order"]:
        nd = st["nodes"][n]
        if n == st["root"]: continue
        s.append(f"{nd['stmt']} := by sorry  -- {'PROVED' if n in S else 'NOT PROVED'}")
    for n in st["order"]:
        for pr in st["nodes"][n]["proofs"]:
            if pr["deps"] and pr["by"].startswith("opus"):
                s.append(f"-- proof of `{n}` from {', '.join(pr['deps'])} (checked by Lean):\n{st['nodes'][n]['stmt']} :={pr['proof'].rstrip()[:2500]}")
    return st["prefix"] + "\n\n" + "\n\n".join(s)


def exploration(k, st, n, m=2):
    att = [json.loads(l) for l in open(SAMPLES)] if os.path.exists(SAMPLES) else []
    att = [a for a in att if a["key"] == k and a["item"] == n]
    tot = sum(a["n"] for a in att); fails = [f for a in att for f in a.get("fails", [])]
    fails = sorted(fails, key=lambda f: len(f["err"]))[:m]
    return tot, "".join(f"\n-- prover attempt (failed):\n{st['nodes'][n]['stmt'] if n in st['nodes'] else st['practice'][n]['stmt']} :={(f['proof'] or '').rstrip()[:1500]}\n-- Lean: {f['err'][:700]}\n" for f in fails)


PROVER_DESC = ("a small automated Lean prover (DeepSeek-Prover-V2-7B, trained on competition mathematics). It writes SHORT tactic proofs well "
               "(`nlinarith`/`linarith` with hint terms, `positivity`, `norm_num`, `omega`, `decide`, `interval_cases`, `field_simp`, `ring_nf`, "
               "`simp`, small `induction`s, a named Mathlib lemma) but cannot plan long proofs. Every round it attempts every open lemma "
               "{N} times; then it is fine-tuned on its own Lean-verified proofs (of lemmas and of PRACTICE problems) and tries again.")
PLAN = """You are the COACH of {desc}

Problem (Lean 4 + Mathlib, Lean v4.35.0; direct proof attempts by a strong model failed):
```lean4
{code}
```

Write a PLAN the prover can complete piece by piece, and PRACTICE problems that train it for the hardest pieces.
Output exactly:
### LEMMAS
one ```lean4 block: 2-5 lemmas named `{thm}_l1`, `{thm}_l2`, ... in order, each followed by `:= by sorry` (a lemma may use earlier lemmas and Mathlib; state every hypothesis it needs), then the theorem `{thm}` with its statement unchanged and a complete proof that uses the lemmas.
### PRACTICE
one ```lean4 block: 6-10 practice problems named `{thm}_p1`, `{thm}_p2`, ..., each standalone and followed by `:= by sorry`: TRUE easier variants, special cases and sub-steps that teach the moves the hardest lemmas need, graded from easy to close to the lemma.
Every lemma must be TRUE and clearly easier than the problem. No `sorry` except as above; no `admit`, `native_decide` or new axioms. Do not write the header again.
If you are confident the formal statement is FALSE or unprovable as written (e.g. a mis-formalization), output only a line `### FALSE` followed by a one-paragraph reason."""
REPLAN = """You are the COACH of {desc}

Problem and plan so far (Lean 4 + Mathlib, Lean v4.35.0). Pieces are marked PROVED or NOT PROVED; a piece with a proof from smaller lemmas is proved once they are.
```lean4
{code}
```
Practice so far (problem: verified proofs / attempts): {prac}

WORK ITEMS (the deepest unproved pieces that block `{thm}`), each with the prover's exploration:
{items}

For each work item do ONE of:
(a) PROVE it yourself: the item with a complete proof (you may use every piece listed before it).
(b) SPLIT it: at most 4 NEW smaller lemmas named `<item>_r{R}_1`, `<item>_r{R}_2`, ... each followed by `:= by sorry`, then the item with its statement unchanged and a complete proof that uses them. New lemmas go right before the item (every earlier piece is in scope). Each must be TRUE, fully stated, clearly easier than the item, and aimed at where the prover's attempts fail.
Then optionally new PRACTICE problems for the prover (at most 6 in all, named `{thm}_r{R}_p1`, ..., standalone, `:= by sorry`): easier variants and sub-steps that teach the moves the open pieces need.
Output, for each work item in the order given: a line `### ITEM <name>` followed by exactly one ```lean4 block; then optionally `### PRACTICE` followed by one ```lean4 block. No `admit`, `native_decide` or new axioms. Do not write the header again."""


def decls(code):
    """-> list of (name, stmt, proof) of theorem/lemma declarations in a code string (robust to column-0 continuation lines)."""
    out = []
    for m in re.finditer(r"^[ \t]*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|nonrec|noncomputable)\s+)*(?:theorem|lemma)\s+([^\s(:{\[⦃]+)", code, re.M):
        sd = HC.find_decl(code[m.start():], m.group(1))
        if sd: out.append((m.group(1), (sd[0] + sd[1]).strip(), sd[2]))
    return out


def opus_call(st, prompt, what):
    B._ouse.all = []
    out = B.opus(prompt)
    use = [u for u in B._ouse.all if u]
    st["opus"].append(dict(what=what, ctx=sum(u["ctx"] for u in use), out=sum(u["out"] for u in use), cost=round(sum(u["cost"] for u in use), 4), t=time.strftime("%H:%M:%S")))
    return out


def compiles_with_sorry(src):
    rc, out = B.lean(src)
    errs = re.findall(r":\d+:\d+: error[^\n]*", out)
    if out.startswith("error: ssh") or out == "error: timeout": return False, "INFRA " + out[-200:]
    return (not errs and rc == 0), "; ".join(errs)[:1500]


def insert_lemmas(st, before, lem, rnd, by):
    """lem: [(name, stmt)] new lemmas inserted right before `before`; they must compile with sorry in context. -> error or ''."""
    taken = set(st["order"]) | set(st["practice"])
    lem = [(n, s) for n, s in lem if n not in taken]
    if not lem: return "no new lemmas"
    src = ctx(st, before) + "".join("\n\n" + s + " := by\n  sorry" for _, s in lem) + "\n"
    ok, err = compiles_with_sorry(src)
    if not ok: return "new lemma statements do not compile: " + err
    i = st["order"].index(before)
    for j, (n, s) in enumerate(lem):
        st["order"].insert(i + j, n); st["nodes"][n] = dict(stmt=s, kind="lemma", round=rnd, proofs=[], parent=before, by=by)
    return ""


def add_practice(st, code, rnd, cap=10):
    taken = set(st["order"]) | set(st["practice"]); n_ok = 0
    for n, s, _ in decls(code)[:cap]:
        if n in taken: continue
        ok, err = compiles_with_sorry(st["prefix"] + "\n\n" + s + " := by\n  sorry\n")
        if ok: st["practice"][n] = dict(stmt=s, round=rnd, proofs=[]); n_ok += 1
        else: st["log"].append(f"r{rnd} practice {n} dropped: {err[:200]}")
    return n_ok


def try_item(st, item, code, rnd):
    """an ITEM answer: new lemmas (sorry) + the item with a proof. Returns '' on success or the error."""
    ds = decls(code)
    mine = [d for d in ds if d[0] == item]
    if not mine: return f"no `{item}` in the block"
    proof = mine[-1][2]
    if B.S.BANNED.search(B.S.strip_comments(proof)): return "banned token in the item's proof"
    newl = [(n, s) for n, s, pr in ds if n != item and n not in st["nodes"] and n not in st["practice"]]
    if newl:
        e = insert_lemmas(st, item, newl, rnd, "opus")
        if e and e != "no new lemmas": return e
    ok, err = B.check(dict(name=item, stmt=st["nodes"][item]["stmt"]), ctx(st, item), [proof])[0]
    if not ok:
        if newl:                      # roll back the inserted lemmas
            for n, _ in newl:
                if n in st["nodes"] and not st["nodes"][n]["proofs"]: st["order"].remove(n); del st["nodes"][n]
        return err or "failed"
    add_proof(st, item, proof, "opus" if not newl else "opus-split", rnd)
    return ""


def coach(k, rnd):
    st = load(k) if os.path.exists(spath(k)) else new_state(k)
    if any(e.get("round") == rnd or e.get("false") for e in st.get("coach", [])): return
    thm = st["root"]; N = 64; desc = PROVER_DESC.replace("{N}", str(N))
    if rnd == 1:
        code = st["prefix"] + "\n\n" + st["nodes"][thm]["stmt"] + " := by\n  sorry"
        prompt = PLAN.format(desc=desc, code=code, thm=thm)
        for tries in range(2):
            out = opus_call(st, prompt, f"plan r{rnd}")
            if re.search(r"^###\s*FALSE", out, re.M):
                st.setdefault("coach", []).append(dict(round=rnd, ok=False, false=True, err=out[-1500:])); save(st)
                print(time.strftime("%H:%M:%S"), k, "coach says FALSE", flush=True); return
            secs = dict(re.findall(r"###\s*(LEMMAS|PRACTICE)\s*\n+```lean4?\n(.*?)```", out, re.S))
            err = try_item(st, thm, secs.get("LEMMAS", ""), rnd) if secs.get("LEMMAS") else "no LEMMAS block"
            if not err: break
            prompt = prompt + f"\n\nYour previous answer:\n{out[-6000:]}\n\nLean reported: {err[:2000]}\nFix it; same output format."
        npr = add_practice(st, secs.get("PRACTICE", ""), rnd) if secs.get("PRACTICE") else 0
        st.setdefault("coach", []).append(dict(round=rnd, ok=not err, err=err[:500], practice=npr))
    else:
        S = proved_set(st)
        if thm in S: st.setdefault("coach", []).append(dict(round=rnd, ok=True, skipped="solved")); save(st); return
        items = blockers(st)
        prac = ", ".join(f"{n}: {len(v['proofs'])}" for n, v in st["practice"].items()) or "none"
        itxt = ""
        for n in items:
            tot, ex = exploration(k, st, n)
            itxt += f"\n## {n}  (prover attempts so far: {tot}, none verified)\n{ex}"
        prompt = REPLAN.format(desc=desc, code=plan_code(st)[-20000:], prac=prac, items=itxt[-12000:], thm=thm, R=rnd)
        out = opus_call(st, prompt, f"replan r{rnd}")
        res = {}
        for m in re.finditer(r"###\s*ITEM\s+(\S+)\s*\n+```lean4?\n(.*?)```", out, re.S):
            n = m.group(1).strip("`")
            if n in items: res[n] = try_item(st, n, m.group(2), rnd)
        bad = {n: e for n, e in res.items() if e}
        if bad:                        # one repair round, as in v3
            fix = prompt + f"\n\nYour previous answer:\n{out[-8000:]}\n\nThese items failed Lean's check:\n" + "\n".join(f"- {n}: {e[:800]}" for n, e in bad.items()) + "\nFix them; output only these items, same format."
            out2 = opus_call(st, fix, f"replan-fix r{rnd}")
            for m in re.finditer(r"###\s*ITEM\s+(\S+)\s*\n+```lean4?\n(.*?)```", out2, re.S):
                n = m.group(1).strip("`")
                if n in bad: res[n] = try_item(st, n, m.group(2), rnd)
        pm = re.search(r"###\s*PRACTICE\s*\n+```lean4?\n(.*?)```", out, re.S)
        npr = add_practice(st, pm.group(1), rnd, cap=6) if pm else 0
        st.setdefault("coach", []).append(dict(round=rnd, items=items, res={n: (e or "ok")[:300] for n, e in res.items()}, practice=npr))
    save(st)
    print(time.strftime("%H:%M:%S"), k, "coach", rnd, st["coach"][-1], flush=True)


def sample(k, rnd, arm, servers, n_open, n_prac):
    st = load(k)
    S = proved_set(st)
    if st["root"] in S or any(e.get("false") for e in st.get("coach", [])): return
    items = [(n, n_open) for n in blockers(st, cap=8)] + ([(st["root"], n_open)] if st["root"] not in blockers(st, cap=8) else [])
    items += [(n, n_prac) for n, v in st["practice"].items() if len(v["proofs"]) < 2]
    def one(it):
        n, N = it
        if N <= 0: return
        stmt = st["nodes"][n]["stmt"] if n in st["nodes"] else st["practice"][n]["stmt"]
        c = ctx(st, n); t = dict(name=n, stmt=stmt)
        m = servers(arm, k, rnd)
        prompt = B.NOCOT.format(name=n, code=(c + "\n\n" + stmt + " := by\n  sorry")[-8000:])
        outs = B.prover(m, prompt, N)
        proofs = [B.extract(o, n) for o in outs]
        uniq, idx = HC.dedup_proofs(proofs)
        res_u = HC.check_all(t, c, uniq)
        res = [res_u[j] for j in idx]
        good = sorted({uniq[j] for j, (ok, e) in enumerate(res_u) if ok}, key=len)
        fails = [dict(proof=uniq[j], err=e[:1000]) for j, (ok, e) in enumerate(res_u) if not ok and uniq[j]]
        fails = sorted(fails, key=lambda f: len(f["err"]))[:3]
        rec = dict(key=k, round=rnd, arm=arm, model=m, item=n, kind="practice" if n in st["practice"] else st["nodes"][n]["kind"], n=N,
                   npass=sum(1 for ok, _ in res if ok), infra=any(e.startswith("INFRA") for _, e in res) or all(not o for o in outs), passes=good[:8], fails=fails,
                   t=time.strftime("%H:%M:%S"))
        with lock:
            with open(SAMPLES, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with cf.ThreadPoolExecutor(8) as ex: list(ex.map(one, items))


def selfsample(k, rnd, attempts=2):
    """CONTROL (b), Opus self-coach: the protocol's sampling step with Opus in place of the prover. Every open piece the prover
    would sample (blockers + the problem) gets one B.opus_task(..., attempts) in exactly the prover's context; passes and failed
    attempts (code + Lean error) are written to the same samples file in the same format, so the coach sees them as before."""
    st = load(k)
    S = proved_set(st)
    if st["root"] in S or any(e.get("false") for e in st.get("coach", [])): return
    items = blockers(st, cap=8) + ([st["root"]] if st["root"] not in blockers(st, cap=8) else [])
    uses = []
    def one(n):
        stmt = st["nodes"][n]["stmt"]; c = ctx(st, n)
        r = B.opus_task(dict(name=n, stmt=stmt), c, "", attempts)
        use = [u for u in r.get("use", []) if u]
        fails = [dict(proof=a["proof"], err=a["err"][:1000]) for a in r.get("att", []) if a.get("proof")]
        rec = dict(key=k, round=rnd, arm="opus", model="opus", item=n, kind=st["nodes"][n]["kind"], n=r["rounds"],
                   npass=1 if r["ok"] else 0, infra=(r.get("why") or "").startswith("INFRA"), passes=[r["proof"]] if r["ok"] else [],
                   fails=sorted(fails, key=lambda f: len(f["err"]))[:3], t=time.strftime("%H:%M:%S"),
                   ctx=sum(u["ctx"] for u in use), out=sum(u["out"] for u in use), cost=round(sum(u["cost"] for u in use), 4))
        with lock:
            uses.append(dict(what=f"self {n} r{rnd}", ctx=rec["ctx"], out=rec["out"], cost=rec["cost"], t=rec["t"]))
            with open(SAMPLES, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with cf.ThreadPoolExecutor(5) as ex: list(ex.map(one, items))
    st = load(k); st["opus"] += uses; save(st)
    print(time.strftime("%H:%M:%S"), k, "selfsample", rnd, [(u["what"], u["cost"]) for u in uses], flush=True)


def ingest(k):
    """fold every verified sample into the state (pieces and practice)."""
    st = load(k)
    for l in open(SAMPLES):
        a = json.loads(l)
        if a["key"] != k: continue
        for pr in a["passes"]:
            by = f"prover-{a['arm']}"
            if a["item"] in st["practice"]:
                if pr not in [q["proof"] for q in st["practice"][a["item"]]["proofs"]]: st["practice"][a["item"]]["proofs"].append(dict(proof=pr, by=by, round=a["round"]))
            elif a["item"] in st["nodes"]: add_proof(st, a["item"], pr, by, a["round"])
    save(st); return st


def data(rnd, keys):
    od = os.path.join(D, f"data_r{rnd}"); os.makedirs(od, exist_ok=True); counts = {}
    for k in keys:
        st = ingest(k); rows = []
        for n, v in list(st["practice"].items()) + [(n, st["nodes"][n]) for n in st["order"]]:
            prs = [q["proof"] for q in v["proofs"] if q["by"].startswith("prover")][:6]     # the prover's OWN verified proofs only
            for pr in prs:
                c = ctx(st, n)
                rows.append(dict(prompt=B.NOCOT.format(name=n, code=(c + "\n\n" + v["stmt"] + " := by\n  sorry")[-8000:]),
                                 response=f"```lean4\n{v['stmt']} :={pr.rstrip()}\n```"))
        with open(os.path.join(od, safe(k) + ".jsonl"), "w") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        counts[k] = len(rows)
    print(json.dumps(counts), flush=True)


def status(keys):
    for k in keys:
        if not os.path.exists(spath(k)): print(k, "no state"); continue
        st = ingest(k); S = proved_set(st)
        opus = sum(o["cost"] for o in st["opus"]); tok = sum(o["ctx"] + o["out"] for o in st["opus"])
        print(f"{k}: root {'PROVED' if st['root'] in S else 'open'}; pieces {len(st['order'])} proved {len(S)}; practice {sum(1 for v in st['practice'].values() if v['proofs'])}/{len(st['practice'])}; "
              f"blockers {blockers(st)}; opus ${opus:.2f} {tok} tok")


if __name__ == "__main__":
    mode = sys.argv[1]
    keys = [l.strip() for l in open(arg("--keys", ""))] if "--keys" in sys.argv else [json.load(open(os.path.join(D, f)))["key"] for f in sorted(os.listdir(D)) if f.endswith(".json")]
    if mode == "coach":
        rnd = int(sys.argv[2])
        with cf.ThreadPoolExecutor(arg("--par", 8)) as ex:
            for f in [ex.submit(coach, k, rnd) for k in keys]:
                try: f.result()
                except Exception as e: print("ERR coach", repr(e)[:400], flush=True)
    elif mode == "sample":
        rnd, arm = int(sys.argv[2]), sys.argv[3]
        sv = [s.split("@") for s in arg("--servers", "").split(",")]; cnt = collections.Counter(); sl = threading.Lock()
        for m, port in sv: B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=m)
        def servers(a, k, r):
            if a == "base":
                with sl: m = min(sv, key=lambda s: cnt[s[0]])[0]; cnt[m] += 1
                return m
            name = f"{safe(k)}_r{r}"                       # adapter of round r, loaded on every LoRA server in --servers
            with sl: port = min(sv, key=lambda s: cnt[s[1]])[1]; cnt[port] += 1
            key = f"{name}@{port}"; B.ARMS[key] = dict(url=f"http://localhost:{port}/v1", model=name); return key
        with cf.ThreadPoolExecutor(arg("--par", 6)) as ex:
            for f in [ex.submit(sample, k, rnd, arm, servers, arg("--n", 64), arg("--np", 32)) for k in keys]:
                try: f.result()
                except Exception as e: print("ERR sample", repr(e)[:400], flush=True)
        for k in keys: ingest(k)
    elif mode == "selfsample":
        rnd = int(sys.argv[2])
        with cf.ThreadPoolExecutor(arg("--par", 4)) as ex:
            for f in [ex.submit(selfsample, k, rnd) for k in keys]:
                try: f.result()
                except Exception as e: print("ERR selfsample", repr(e)[:400], flush=True)
        for k in keys: ingest(k)
    elif mode == "data": data(int(sys.argv[2]), keys)
    elif mode == "status": status(keys)
