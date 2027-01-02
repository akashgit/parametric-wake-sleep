"""E0 of the paper (docs/paper/main.tex, Sec. 'E0' and Appendix A): which training objective moves the prover onto open lemmas?
Mac-side driver: boards -> pairs -> (train on GPU hosts: scripts/remote/e0_sft.py, e0_rl.py) -> attack -> report.

  boards   read the factorized loop's final boards (runs/bp/fps/A/loop): every lemma of every plan with its exact prover prompt
           (T.step_prompt(lib, c, n, st) with th.ctx(n, allowed), allowed = the final board's verified pieces), its status
           (open / prover-verified / frontier-verified / pending = prover proof that uses an unproved piece), the verified proofs
           (<= 3 per lemma), logged failed attempts (<= 2 per round) and a rate estimate npass/n (NOT a pass rate: sampling stopped at
           the first verified chunk; used only for marginal weighting and NFT's r).
           Fixed splits (seeded, chosen before any E0 outcome): 4 set-aside boards (learning-rate sweep), the other 34 in two halves
           (start-prover ablation), open lemmas in two folds per board (RL arms), 10% of prover-verified lemmas held out (narrowing).
           -> runs/bp/rt/E0/boards.json
  pairs    training data, one set per theorem and arm -> runs/bp/rt/E0/data/{arm}/t{tid}.jsonl ({prompt, response[, neg, r]}):
             A   the theorem's own prover-verified pairs (held-out lemmas excluded; near-duplicate statements removed; no pair whose
                 statement matches an open lemma), marginal weighting (rate <= 1/8: x2; rate >= 1/2: at most 2 pairs) and context
                 augmentation (p = 0.5: 1-3 verified neighbouring lemmas added to the prompt as facts);
             A0  A without marginal weighting and context augmentation;
             E   A + the frontier model's verified lemma proofs on the board (direct proofs, no sub-lemmas), same format;
             B   A + failed attempts on the training lemmas (neg=1, r = rate estimate), for the NFT loss;
             S1, S2  start-prover data: the A pairs of every board of half 1 / half 2 (pooled); the ablation 'A from a start prover'
                 trains theorem t's A adapter on top of the start prover of the OTHER half.
           -> also runs/bp/rt/E0/pairs.jsonl (one summary row per theorem and arm)
  check    self-test of the checker on a few verified proofs and failures.
  attack ARM [--n 256]  256 samples per evaluation lemma (held-out open lemmas + held-out verified lemmas) from ARM's model for that
           theorem, no stopping at the first success; every distinct candidate checked; -> runs/bp/rt/E0/attack.jsonl
  report   unbiased pass@1 / pass@128 / coverage, newly provable, narrowing; paired Wilcoxon + sign test vs A, Holm over B-E.
Checker (stricter than B.check, no confirm-alone step needed): each batch of candidates is compiled once with `#print axioms` for
every candidate appended at the end of the file; a candidate passes only if its range has no error and no sorry warning AND its
axioms line exists and lists only propext / Classical.choice / Quot.sound (a candidate that swallows the rest of the file, e.g. by an
unterminated comment, also swallows the axioms lines, so nothing after it can pass)."""
import zlib, collections, concurrent.futures as cf, hashlib, json, math, os, random, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = ["fps.py", "e0", "A", "--items", os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/adapt2/main/definitive38.json")]
import importlib.util
_spec = importlib.util.spec_from_file_location("fps", os.path.join(HERE, "fps.py")); F = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(F)
sys.argv = _argv
B, T = F.B, F.T
OUT = os.path.join(B.ROOT, "runs/bp/rt/E0"); os.makedirs(f"{OUT}/data", exist_ok=True)
LOOP = os.path.join(B.ROOT, "runs/bp/fps/A/loop")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
lock = threading.Lock()
STD = {"propext", "Classical.choice", "Quot.sound"}
ITEMS = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}
SEED = 20261231
SETASIDE = sorted(random.Random(SEED).sample(sorted(ITEMS), 4))
_rest = [t for t in sorted(ITEMS) if t not in SETASIDE]; random.Random(SEED + 1).shuffle(_rest)
HALF = {t: (1 if i < len(_rest) // 2 else 2) for i, t in enumerate(_rest)}
norm = lambda s: re.sub(r"\s+", " ", s).strip()
body = lambda s: re.sub(r"^.*?\b(lemma|theorem)\s+\S+\s*", "", norm(re.sub(r"/--.*?-/", "", s, flags=re.S)))   # statement without its name


def response(stmt, proof): return f"```lean4\n{stmt} :={proof.rstrip()}\n```"


# ------------------------------------------------------------------------------------------------ boards
def boards(final_only=True):
    st = {y["tid"]: y for y in jl(f"{LOOP}/status.jsonl") if y.get("final")}
    out = {}
    for tid in sorted(ITEMS):
        if final_only and tid not in st: continue
        if not os.path.exists(f"{LOOP}/trees/{tid}.json"): continue
        th = F.Theorem("loop", ITEMS[tid]); RS = th.resolve(); allowed = set(RS); lib, tp, t, r = F.tinfo(ITEMS[tid])
        L = []
        for n in th.all_nodes():
            stmt = th.stmt(n); _, c = th.ctx(n, allowed); recs = th.REC.get(n, [])
            ns, nps = sum(y["n"] for y in recs), sum(y["npass"] for y in recs)
            opus = [a["proof"] for a in th.tt["asm"].get(n, []) if not a["deps"]]
            if th.PP.get(n): status = "prover"
            elif n in RS: status = "frontier" if RS[n][0] == "opus" else "assembled"
            else: status = "open"
            fails = []
            for y in recs:
                for p, e in y.get("fails", []):
                    if p and p.strip() not in [f[0].strip() for f in fails]: fails.append((p, e[:300]))
            L.append(dict(name=n, stmt=stmt, ctx=c, prompt=T.step_prompt(lib, c, n, stmt), status=status, proofs=th.PP.get(n, [])[:3],
                          opus=opus[:3], fails=fails, n=ns, npass=nps, rate=(nps / ns if ns else None), plan=th.plan_of(n)))
        rng = random.Random(SEED + tid)
        pv = [x["name"] for x in L if x["status"] == "prover"]; k = max(1, round(0.1 * len(pv))) if len(pv) >= 5 else 0
        held = set(rng.sample(sorted(pv), k)) if k else set()
        op = sorted(x["name"] for x in L if x["status"] == "open"); rng.shuffle(op); fold = {n: i % 2 for i, n in enumerate(op)}
        for x in L:
            x["heldout"] = x["name"] in held; x["fold"] = fold.get(x["name"])
        out[tid] = dict(tid=tid, name=ITEMS[tid]["name"], solved=bool(st.get(tid, {}).get("solved")), setaside=tid in SETASIDE,
                        half=HALF.get(tid), lemmas=L)
    json.dump(out, open(f"{OUT}/boards.json", "w"))
    n = lambda s: sum(x["status"] == s for b in out.values() for x in b["lemmas"])
    print(f"boards {len(out)} (set aside {SETASIDE}); lemmas {sum(len(b['lemmas']) for b in out.values())}: open {n('open')}, "
          f"prover {n('prover')} (held out {sum(x['heldout'] for b in out.values() for x in b['lemmas'])}), frontier {n('frontier')}, "
          f"assembled {n('assembled')}")
    return out


def load_boards(): return {int(k): v for k, v in json.load(open(f"{OUT}/boards.json")).items()}


# ------------------------------------------------------------------------------------------------ pairs
def augment(x, L, rng):
    """context augmentation: 1-3 verified neighbouring lemmas (not already in the context) added as facts before the target."""
    nb = [y for y in L if y["status"] in ("prover", "frontier") and not y["heldout"] and y["name"] != x["name"]
          and not re.search(r"(?<![\w'.])" + re.escape(y["name"]) + r"(?![\w'])", x["ctx"])]
    if not nb: return None
    pick = rng.sample(nb, min(len(nb), rng.randint(1, 3)))
    return x["ctx"] + "\n\n" + "\n\n".join(y["stmt"] + " := by\n  sorry" for y in pick)


def theorem_pairs(b, arm, rng):
    L = b["lemmas"]; lib = F.tinfo(ITEMS[b["tid"]])[0]
    open_bodies = {body(x["stmt"]) for x in L if x["status"] == "open"}
    seen, P = set(), []
    for x in L:
        if x["heldout"] or body(x["stmt"]) in open_bodies or body(x["stmt"]) in seen: continue
        srcs = []
        if x["status"] == "prover": srcs = [("prover", p) for p in x["proofs"]]
        if arm == "E" and x["opus"] and x["status"] in ("frontier", "assembled", "prover"): srcs += [("frontier", p) for p in x["opus"][:1]]
        if not srcs: continue
        seen.add(body(x["stmt"]))
        own = [s for s in srcs if s[0] == "prover"]; fr = [s for s in srcs if s[0] == "frontier"]
        reps = 1
        if arm != "A0" and x["rate"] is not None and own:
            if x["rate"] >= 0.5: own = own[:2]
            elif x["rate"] <= 1 / 8: reps = 2
        for _ in range(reps):
            for src, p in own + fr:
                prompt = x["prompt"]
                if arm != "A0" and rng.random() < 0.5:
                    c = augment(x, L, rng)
                    if c: prompt = T.step_prompt(lib, c, x["name"], x["stmt"])
                P.append(dict(prompt=prompt, response=response(x["stmt"], p), lemma=x["name"], src=src))
        if arm == "B" and x["status"] == "prover" and x["rate"] is not None:
            r = min(max(x["rate"], 0.02), 0.98)
            for p, e in x["fails"]:
                P.append(dict(prompt=x["prompt"], response=response(x["stmt"], p), lemma=x["name"], src="fail", neg=1, r=r))
    return P


def pairs():
    Bd = load_boards(); summ = []
    for arm in ("A", "A0", "B", "E"):
        os.makedirs(f"{OUT}/data/{arm}", exist_ok=True)
        for tid, b in Bd.items():
            P = theorem_pairs(b, arm, random.Random(SEED + 7 * tid + zlib.crc32(arm.encode()) % 1000))
            with open(f"{OUT}/data/{arm}/t{tid}.jsonl", "w") as f:
                for p in P: f.write(json.dumps(p) + "\n")
            summ.append(dict(arm=arm, tid=tid, pairs=len(P), lemmas=len({p["lemma"] for p in P}), neg=sum(p.get("neg", 0) for p in P),
                             frontier=sum(p["src"] == "frontier" for p in P)))
    os.makedirs(f"{OUT}/data/S", exist_ok=True)
    for h in (1, 2):
        P = [p for tid, b in Bd.items() if b["half"] == h for p in jl(f"{OUT}/data/A/t{tid}.jsonl")]
        with open(f"{OUT}/data/S/half{h}.jsonl", "w") as f:
            for p in P: f.write(json.dumps(p) + "\n")
        summ.append(dict(arm=f"S{h}", tid=None, pairs=len(P), boards=sorted(t for t, b in Bd.items() if b["half"] == h)))
    with open(f"{OUT}/pairs.jsonl", "w") as f:
        for s in summ: f.write(json.dumps(s) + "\n")
    for arm in ("A", "A0", "B", "E"):
        S = [s for s in summ if s["arm"] == arm]
        print(f"{arm}: {sum(s['pairs'] for s in S)} pairs over {len(S)} theorems (min {min(s['pairs'] for s in S)}, "
              f"max {max(s['pairs'] for s in S)}); neg {sum(s['neg'] for s in S)}; frontier {sum(s['frontier'] for s in S)}")
    for s in summ:
        if s["arm"] in ("S1", "S2"): print(s["arm"], s["pairs"], "pairs from boards", s["boards"])


# ------------------------------------------------------------------------------------------------ checker
import fcntl, subprocess
# E0_LEAN_HOSTS e.g. "wsp.minic:40,rhbuild.minic:31,wsp5.minic:100@48": host:slots[@first slot index]. Slot i of a host is the lock file
# bplean_{host}_{i}, shared with B.slot (BP_SLOTS) of other tools on that host; @48 skips slots 0-47 that another tool (the loop) uses.
# Sizing (1 Jan): slots <= memory cap / worst per-check anonymous memory (~6 GB measured) x 0.6.
HOSTS = [(h.split(":")[0], int(h.split(":")[1].split("@")[0]), int(h.split("@")[1]) if "@" in h else 0)
         for h in os.environ.get("E0_LEAN_HOSTS", "").split(",") if h]
HOSTS_FILE = os.environ.get("E0_LEAN_HOSTS_FILE", "")   # if set: the same syntax as E0_LEAN_HOSTS in a file, re-read every 60 s
_hosts_t = [0.0]


def _refresh_hosts():
    if not HOSTS_FILE or time.time() - _hosts_t[0] < 60: return
    _hosts_t[0] = time.time()
    try:
        txt = open(HOSTS_FILE).read().strip()
        new = [(h.split(":")[0], int(h.split(":")[1].split("@")[0]), int(h.split("@")[1]) if "@" in h else 0) for h in txt.split(",") if h]
        if new: HOSTS[:] = new
    except Exception: pass


QUIET = os.environ.get("E0_QUIET_HOST", "wsp7.minic")   # resource-limited single candidates are re-checked once here (own pool, 8 slots)
E0_J = int(os.environ.get("E0_LEAN_J", 1)); _hl = threading.Lock(); _rr = [0]


def lean_multi(src):
    """B.lean over several Lean hosts (E0_LEAN_HOSTS): take a free slot on any host (own lock pool per host, same files as B.slot),
    compile there with `lean -j E0_LEAN_J`. Falls back to B.lean when E0_LEAN_HOSTS is unset."""
    with _hl: _refresh_hosts()
    if not HOSTS: return B.lean(src)
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    while True:
        with _hl: _refresh_hosts(); start = _rr[0]; _rr[0] += 1
        for k in range(len(HOSTS)):
            h, n, o = HOSTS[(start + k) % len(HOSTS)]
            for i in range(o, o + n):
                f = open(f"/tmp/pc/locks/bplean_{h.split('.')[0]}_{i}", "w")
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError: f.close(); continue
                try: return _lean_on(h, i, src)
                finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
        time.sleep(2)


def lean_quiet(src):
    """one compile on the quiet host, own lock pool bplean_quiet_{0..7} (same limits: -M, watchdog, 1180 s)."""
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    while True:
        for i in range(8):
            f = open(f"/tmp/pc/locks/bplean_quiet_{i}", "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: f.close(); continue
            try: return _lean_on(QUIET, 100 + i, src)
            finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
        time.sleep(2)


def _lean_on(h, i, src):
    ssh = [f"ControlPath=/tmp/pc/ssh-%C-h{i // 8}" if x.startswith("ControlPath=") else x for x in B.S.SSH]
    cmd = (f'cd {B.S.RBASE}/grh && f=$(mktemp /tmp/bpXXXXXX.lean) && cat > $f && timeout -s KILL 1180 lake env lean -M {B.LEAN_MEM} -j {E0_J} $f; '
           f'rc=$?; [ -f $f.memkill ] && echo "excessive memory (watchdog killed this check)"; rm -f $f $f.memkill; exit $rc')
    for attempt in range(6):
        t0 = time.time()
        try:
            r = subprocess.run(ssh + [h, B.S.RENV + cmd], input=src.encode(), capture_output=True, timeout=1200)
            out = (r.stdout + r.stderr).decode(errors="replace"); rc = r.returncode
            if rc == 255 and attempt < 5 and not re.search(r":\d+:\d+: (error|warning)", out):
                time.sleep(random.uniform(10, 30) * (attempt + 1)); continue
            if rc == 137 and time.time() - t0 > 1150: out += "\nexcessive time (remote timeout, 1180 s)"
            if rc == 0 and B.CRASH.search(out): rc = 99
            return rc, out
        except subprocess.TimeoutExpired: return 1, "error: timeout"
        except Exception as e: err = str(e); time.sleep(10)
    return 1, f"error: ssh {err}"


CACHE = {}; CACHE_F = f"{OUT}/check_cache.jsonl"
_cnorm = lambda p: re.sub(r"\s+", " ", B.S.strip_comments(p)).strip()
def load_cache():
    for y in jl(CACHE_F): CACHE[(y["lemma"], y["ctx"], y["cand"])] = y["ok"]


def check_cached(name, stmt, ctx, proofs):
    """check() with a verdict cache shared by all arms, keyed by (lemma, context hash, candidate without comments/whitespace)."""
    ch = hashlib.md5(ctx.encode()).hexdigest()[:12]; keys = [_cnorm(p) if p else None for p in proofs]
    todo = [i for i, k in enumerate(keys) if k is not None and (name, ch, k) not in CACHE]
    res = check(name, stmt, ctx, [proofs[i] for i in todo]) if todo else []
    new = []
    for i, r in zip(todo, res):
        if r is None: continue
        CACHE[(name, ch, keys[i])] = r[0]; new.append(dict(lemma=name, ctx=ch, cand=keys[i], ok=r[0], why=r[1]))
    if new:
        with lock, open(CACHE_F, "a") as f:
            for y in new: f.write(json.dumps(y) + "\n")
    if any(r is None for r in res): return [None] * len(proofs)
    return [(CACHE[(name, ch, k)], "") if k is not None else (False, "none") for k in keys]


def check(name, stmt, ctx, proofs, batch=16):
    """-> list of (ok, why) per proof (None = unchecked). Batches compiled once with #print axioms per candidate."""
    res = [(False, "none")] * len(proofs); idx = []
    for i, p in enumerate(proofs):
        if p is None: continue
        if B.S.BANNED.search(B.S.strip_comments(p)): res[i] = (False, "banned"); continue
        idx.append(i)
    head = ctx + "\n\n"; first = head.count("\n") + 1
    def run(ids, quiet=False):
        src, ranges, line = head, [], first
        for i in ids:
            nm = f"{name}_e0c{i}"
            st = re.sub(r"((?:theorem|lemma)\s+)" + re.escape(name) + r"(?![\w'.])", r"\g<1>" + nm, stmt, count=1)
            blk = st + " :=" + proofs[i].rstrip() + "\n\n"; ranges.append((i, nm, line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
        src += "".join(f"#print axioms {nm}\n" for _, nm, _, _ in ranges)
        rc, out = lean_quiet(src) if quiet else lean_multi(src)
        if out == "error: timeout" or out.startswith("error: ssh"): return None, out
        errs = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: error", out)]
        sw = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out)]
        ax = {}
        for n_, a_ in re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out):
            ax[n_.split(".")[-1]] = {a.strip() for a in (a_ or "").split(",") if a.strip()}
        if rc != 0 and not errs: return None, f"lean exited {rc} without errors: " + out[-200:]
        r = {}
        for i, nm, a, b in ranges:
            e = [l for l in errs if a <= l <= b]; s = [l for l in sw if a <= l <= b]
            if e: r[i] = (False, "error")
            elif s: r[i] = (False, "sorry")
            elif nm not in ax: r[i] = (False, "no axioms line")
            elif ax[nm] - STD: r[i] = (False, f"axioms {sorted(ax[nm] - STD)}")
            else: r[i] = (True, "")
        return r, out
    def split(ids):
        r, out = run(ids)
        if r is not None:
            miss = [i for i in ids if r[i] == (False, "no axioms line")]     # possibly swallowed by an earlier candidate: re-check apart
            if len(miss) > 1 and re.search(r"memory_exception|excessive memory|out of memory|excessive time", out):
                with cf.ThreadPoolExecutor(len(miss)) as ex:          # killed mid-batch: the rest one at a time, all at once (as below)
                    for p in ex.map(lambda i: split([i]), miss): r.update(p)
            elif miss and len(ids) > 1:
                h = max(1, len(miss) // 2) if len(miss) == len(ids) else len(miss)
                for part in ([miss[:h], miss[h:]] if h < len(miss) else [miss]):
                    if part: r.update(split(part))
            return r
        if len(ids) == 1:
            if re.search(r"memory_exception|excessive memory|out of memory|excessive time", out):
                r2, out2 = run(ids, quiet=True)          # a busy host must not turn a proof into a failure: re-check once on the quiet host
                with lock, open(f"{OUT}/resource.jsonl", "a") as fh:
                    fh.write(json.dumps(dict(lemma=name, cand=proofs[ids[0]], first=out[-300:], quiet=None if r2 is None else r2[ids[0]],
                                             quiet_out=out2[-300:])) + "\n")
                if r2 is not None and r2[ids[0]][0]: return r2
                if r2 is None and re.search(r"memory_exception|excessive memory|out of memory|excessive time", out2): return {ids[0]: (False, "resource limit")}
                return r2 if r2 is not None else {ids[0]: None}
            return {ids[0]: None}
        if re.search(r"memory_exception|excessive memory|out of memory|excessive time|^error: timeout", out):
            # (from the RL arms on, 1 Jan 06:40 EST) a batch that hit a resource limit is re-checked one candidate at a time, all at once,
            # instead of by sequential halving (up to 5 x 1180 s per lemma). Same verdict rule: each candidate alone, same limits.
            with cf.ThreadPoolExecutor(len(ids)) as ex: parts = list(ex.map(lambda i: split([i]), ids))
            return {k: v for p in parts for k, v in p.items()}
        h = len(ids) // 2; return {**split(ids[:h]), **split(ids[h:])}
    groups = [idx[k:k + batch] for k in range(0, len(idx), batch)]
    if groups:
        with cf.ThreadPoolExecutor(min(int(os.environ.get("E0_GROUPS", 8)), len(groups))) as ex:
            for r in ex.map(split, groups):
                for i, v in r.items(): res[i] = v
    return res


def selftest():
    Bd = load_boards(); n = 0
    for tid, b in Bd.items():
        for x in b["lemmas"]:
            if x["status"] == "prover" and x["fails"] and n < 3:
                n += 1; ps = [x["proofs"][0].rstrip() + "\n\n/-"] + x["proofs"][:2] + [f[0] for f in x["fails"][:2]] + [" by\n  sorry"]
                r = check(x["name"], x["stmt"], x["ctx"], ps)
                print(tid, x["name"][-40:], [ok for ok, _ in r], "(expect F, T,T/F.., F,F, F)")


# ------------------------------------------------------------------------------------------------ attack
def passk(n, c, k):
    if n - c < k: return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


HALFOF = {}
ARMS = {}   # arm -> function(tid, lemma) -> (served model name, url): filled from runs/bp/rt/E0/servers.json
def load_servers():
    S = json.load(open(f"{OUT}/servers.json"))
    for k, v in S.items(): ARMS[k] = v
    return S


def eval_lemmas(Bd, tids=None, setaside=False):
    """E0's evaluation lemmas: open + held-out verified lemmas of the 34 boards. setaside=True (learning-rate sweep, RL runs trained
    on fold 0): the 4 set-aside boards' fold-1 open lemmas + held-out verified lemmas."""
    for tid, b in Bd.items():
        if b["setaside"] != setaside or (tids and tid not in tids): continue
        for x in b["lemmas"]:
            if setaside and x["fold"] == 0 and "--all-folds" not in sys.argv: continue
            if x["status"] == "open" or x["heldout"]: yield tid, x


def model_for(arm, tid, x):
    """served model name for (arm, theorem, lemma): RL arms use the fold run that did not touch the lemma's fold."""
    S = ARMS[arm]; m = S.get("model", "").format(tid=tid, fold=(1 - x["fold"]) if x["fold"] is not None else 0, half=3 - (HALFOF.get(tid) or 1))
    h = zlib.crc32(f"{tid}{x['name']}".encode())
    if "targets" in S: return tuple(S["targets"][h % len(S["targets"])])        # several servers with their own model names
    if "urls_by_half" in S: urls = S["urls_by_half"][str(3 - HALFOF[tid])]     # start-prover arm: the start prover of the OTHER half
    elif "where" in S: urls = S["where"].get(m) or [None]                        # RL arms: the host that trained the adapter
    else: urls = S.get("urls") or [S["url"]]
    return urls[zlib.crc32(f"{tid}{x['name']}".encode()) % len(urls)], m


PER_URL = int(os.environ.get("E0_PER_URL", "0"))   # >0: at most this many lemmas sampling at once per server, across all processes


_srv_t = [0.0]


def all_targets(arm, tid, x):
    """every (url, model) that serves this (arm, theorem, lemma); they hold the same weights, so the choice does not change results.
    servers.json is re-read every 2 minutes, so servers added while an attack runs are used."""
    with lock:
        if time.time() - _srv_t[0] > 120:
            try: load_servers()
            except Exception: pass
            _srv_t[0] = time.time()
    S = ARMS[arm]
    if "targets" in S: return [tuple(t) for t in S["targets"]]
    url, m = model_for(arm, tid, x)
    if "where" in S:                                                # adapters served only where they were trained (RL arms)
        while m not in ARMS[arm]["where"]:                          # not served yet (e.g. a re-run still training): wait for servers.json
            time.sleep(60)
            with lock: load_servers()
        return [(u, m) for u in ARMS[arm]["where"][m]]
    urls = S["urls_by_half"][str(3 - HALFOF[tid])] if "urls_by_half" in S else (S.get("urls") or [S["url"]])
    return [(u, m) for u in urls]


def gpu_slot(targets):
    """file-lock slot on the least busy server: one lemma's 256 samples share their prompt, so few lemmas per server keep the batch's
    common prefix (cascade attention) and the KV cache for generation. Returns (url, model, lockfile)."""
    os.makedirs("/tmp/pc/locks", exist_ok=True); off = random.randrange(len(targets))
    while True:
        for k in range(PER_URL):
            for j in range(len(targets)):
                u, m = targets[(off + j) % len(targets)]
                f = open(f"/tmp/pc/locks/e0gpu_{re.sub(r'[^0-9A-Za-z]', '_', u)}_{k}", "w")
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return u, m, f
                except OSError: f.close()
        time.sleep(1)


GOEDEL = ("Complete the following Lean 4 code. The earlier declarations are given facts (their proofs are elided with `sorry`); "
          "prove only the final theorem `{name}`.\n\n```lean4\n{code}\n```\n\n"
          "Before producing the Lean 4 code to formally prove the given theorem, provide a detailed proof plan outlining the main proof steps and strategies.\n"
          "The plan should highlight key ideas, intermediate lemmas, and proof structures that will guide the construction of the final formal proof.")


def arm_prompt(arm, x):
    """the lemma's prompt for this arm: E0's NOCOT prompt, or (servers.json "prompt": "goedel") the same code in Goedel-Prover-V2's own
    prompt (it plans in a thinking block before the final code block)."""
    if ARMS.get(arm, {}).get("prompt") == "goedel":
        return GOEDEL.format(name=x["name"], code=re.search(r"```lean4\n(.*)\n```", x["prompt"], re.S).group(1))
    return x["prompt"]


def sample(url, model, prompt, n, max_tokens=6000):
    """n samples at temperature 1; with PROVER_TOP1_SHARE > 0 (bpwake.top1_split; runs started after 1 Jan 2027) that share at top_p 1.0
    and the rest at 0.95, for every arm alike."""
    if B.TOP1_SHARE > 0:
        outs, gen = [], 0
        for c, p in B.top1_split(n):
            o, g = _sample(url, model, prompt, c, max_tokens, p); outs += o; gen += g
        return outs, gen
    return _sample(url, model, prompt, n, max_tokens, 0.95)


def _sample(url, model, prompt, n, max_tokens, top_p):
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": prompt}], n=n, temperature=1.0, top_p=top_p, max_tokens=max_tokens)).encode()
    import urllib.request
    for a in range(10):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=3600))
            return [c["message"]["content"] or "" for c in r["choices"]], (r.get("usage") or {}).get("completion_tokens", 0)
        except Exception as e: err = e; time.sleep(30)
    raise RuntimeError(f"sampling failed: {err}")


REDO = [False]


def attack(arm):
    Bd = load_boards(); load_servers(); load_cache(); HALFOF.update({t: b["half"] for t, b in Bd.items()}); N = B.arg("--n", 256); tids = {int(t) for t in B.arg("--tids", "").split(",") if t}
    sa = "--setaside" in sys.argv; f = f"{OUT}/" + B.arg("--out", "sweep_attack.jsonl" if sa else "attack.jsonl")
    done = {(y["arm"], y["tid"], y["lemma"]) for y in jl(f) if not y.get("infra")}
    if "--redo-long" in sys.argv:
        # rows written before 1 Jan 00:00 EST whose total time passed 1180 s could hide a single-candidate timeout on a busy host (the
        # old checker scored it as a failure without logging why). Re-run them with fresh samples and without cached verdicts for their
        # lemma; the report keeps the last row per (arm, theorem, lemma).
        long = {(y["arm"], y["tid"], y["lemma"]) for y in jl(f) if not y.get("infra") and y["secs"] > 1180 and not y.get("redo") and not y.get("chk2")}
        redone = {(y["arm"], y["tid"], y["lemma"]) for y in jl(f) if y.get("redo")}
        done = {k for k in done if k not in long or k in redone}
        lem = {l for a_, t_, l in long if a_ == arm}
        for k in [k for k in CACHE if k[0] in lem]: del CACHE[k]
        REDO[0] = True
    todo = [(tid, x) for tid, x in eval_lemmas(Bd, tids, sa) if (arm, tid, x["name"]) not in done]
    if REDO[0]: todo = [(tid, x) for tid, x in todo if (arm, tid, x["name"]) in long]     # only the long rows (a normal run may still be going)
    if "--open-only" in sys.argv: todo = [(tid, x) for tid, x in todo if x["status"] == "open"]
    random.Random(f"{arm}{len(todo)}").shuffle(todo)      # interleave theorems, so servers that hold only some adapters stay busy
    print(f"attack {arm}: {len(todo)} lemmas x {N} samples", flush=True)
    def one(job):
        tid, x = job; t0 = time.time(); lk = None
        if PER_URL > 0: url, model, lk = gpu_slot(all_targets(arm, tid, x))
        else: url, model = model_for(arm, tid, x)
        try: outs, gen = sample(url, model, arm_prompt(arm, x), N, ARMS[arm].get("max_tokens", 6000))
        except Exception as e:
            W(f, dict(arm=arm, tid=tid, lemma=x["name"], infra=True, why=str(e)[:200])); return
        finally:
            if lk: fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
        cands = [B.extract(o, x["name"]) for o in outs]
        dist = sorted({c.strip() for c in cands if c}); mult = collections.Counter(c.strip() for c in cands if c)
        r = check_cached(x["name"], x["stmt"], x["ctx"], dist)
        if any(v is None for v in r):
            W(f, dict(arm=arm, tid=tid, lemma=x["name"], infra=True, why="lean unavailable")); return
        okd = [d for d, (ok, _) in zip(dist, r) if ok]
        c = sum(mult[d] for d in okd)
        rec = dict(arm=arm, tid=tid, lemma=x["name"], status=x["status"], heldout=x["heldout"], fold=x["fold"], model=model, n=N, c=c,
                   distinct=len(dist), distinct_ok=len(okd), proofs=sorted(okd, key=len)[:3], gen_tokens=gen, secs=round(time.time() - t0),
                   chk2=True, **({"redo": True} if REDO[0] else {}))
        W(f, rec); print(f"{arm} t{tid} {x['name'][-40:]} {x['status']}: {c}/{N} ({len(okd)}/{len(dist)} distinct) {rec['secs']}s", flush=True)
    with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, todo))


def W(path, rec):
    with lock, open(path, "a") as f: f.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------------------------------------ report
def report():
    from scipy.stats import wilcoxon, binomtest
    A = collections.defaultdict(dict)
    for y in jl(f"{OUT}/attack.jsonl"):
        if y.get("infra"): continue
        k = (y["tid"], y["lemma"]); old = A[y["arm"]].get(k)
        if old is not None and "--pool" in sys.argv:        # all rows count: a verified proof from a first pass stays verified after a redo
            y = dict(y, c=old["c"] + y["c"], n=old["n"] + y["n"], proofs=(old.get("proofs") or []) + (y.get("proofs") or []))
        A[y["arm"]][k] = y
    arms = [a for a in ("base", "A", "A0", "As", "B", "C", "D", "E", "Aw") if a in A]
    def stat(arm, sel):
        R = [y for k, y in A[arm].items() if sel(y)]
        return dict(n=len(R), cov=sum(passk(y["n"], y["c"], 128) for y in R) / max(1, len(R)), p1=sum(y["c"] / y["n"] for y in R) / max(1, len(R)),
                    any=sum(y["c"] > 0 for y in R))
    isopen = lambda y: y["status"] == "open"; isheld = lambda y: y["heldout"]
    base = A.get("base", {})
    rows = []
    for a in arms:
        so = stat(a, isopen); sh = stat(a, isheld)
        newp = sum(1 for k, y in A[a].items() if isopen(y) and y["c"] > 0 and k in base and base[k]["c"] == 0)
        nar = [passk(y["n"], y["c"], 256) for k, y in A[a].items() if isheld(y)]
        mix = [1 - (math.comb(base[k]["n"] - base[k]["c"], 128) / math.comb(base[k]["n"], 128)) * (math.comb(y["n"] - y["c"], 128) / math.comb(y["n"], 128))
               for k, y in A[a].items() if isheld(y) and k in base]
        rows.append((a, so, sh, newp, sum(nar) / max(1, len(nar)), sum(mix) / max(1, len(mix))))
        print(f"{a:5s} open n={so['n']:4d} coverage@128 {so['cov']:.3f} pass@1 {so['p1']:.4f} any {so['any']:3d} newly-provable {newp:3d} | "
              f"held-out verified n={sh['n']} pass@256 {sum(nar) / max(1, len(nar)):.3f} 1:1 mix {sum(mix) / max(1, len(mix)):.3f}")
    # held-out verified lemmas: per-try rate (mean c/n) and a sign test of each arm against base (lemmas up : down)
    print("\nheld-out verified lemmas: per-try rate, and vs base (lemmas up : down, sign test)")
    for a in arms:
        keys = [k for k, y in A[a].items() if isheld(y) and k in base]
        pr = sum(A[a][k]["c"] / A[a][k]["n"] for k in keys) / max(1, len(keys))
        r_ = lambda y: y["c"] / y["n"]                # 1 Jan ~23:10: compare per-try RATES; pooled counts had compared unequal n (base has n=512 on some lemmas)
        up = sum(1 for k in keys if r_(A[a][k]) > r_(base[k])); dn = sum(1 for k in keys if r_(A[a][k]) < r_(base[k]))
        print(f"{a:5s} n={len(keys)} per-try {pr:.3f}  up:down {up}:{dn}  sign p={binomtest(up, up + dn).pvalue if up + dn else 1.0:.2g}")
    # all trained provers together vs base on open lemmas (reached by any trained arm and never by base, and the reverse)
    tr = [a for a in arms if a != "base"]; okeys = [k for k, y in base.items() if isopen(y)]
    any_t = {k for k in okeys if any(k in A[a] and A[a][k]["c"] > 0 for a in tr)}; any_b = {k for k in okeys if base[k]["c"] > 0}
    print(f"open lemmas reached: by some trained arm {len(any_t)}, by base {len(any_b)}; trained-only {len(any_t - any_b)}, base-only {len(any_b - any_t)}")
    # in-loop yield: distinct open lemmas verified by the arm, in its 256-sample attack or (RL arms) in training rollouts on its own
    # fold; GPU-hours: training (SFT gpu_log / RL done.json, copied to runs/bp/rt/E0/gpu/) — the attack is equal for every arm
    Bd = load_boards(); isopen_k = {(t, x["name"]) for t, b in Bd.items() if not b["setaside"] for x in b["lemmas"] if x["status"] == "open"}
    roll = collections.defaultdict(set)
    for y in jl(f"{OUT}/rollouts_all.jsonl"):
        if y.get("kind") == "open" and (y["tid"], y["lemma"]) in isopen_k: roll[y["arm"]].add((y["tid"], y["lemma"]))
    gpu = collections.defaultdict(float)
    for y in jl(f"{OUT}/gpu/sft.jsonl"): gpu[y["arm"]] += y.get("gpu_secs", 0) + y.get("merge_secs", 0) / 2
    for y in jl(f"{OUT}/gpu/rl.jsonl"): gpu[y["arm"]] += y.get("gpu_secs", 0)
    print("\narm    in-loop yield (distinct open lemmas: attack | rollouts | union)   training GPU-h")
    for a in arms:
        att = {k for k, y in A[a].items() if y["status"] == "open" and y["c"] > 0}
        print(f"{a:5s}  {len(att):3d} | {len(roll.get(a, set())):3d} | {len(att | roll.get(a, set())):3d}   {gpu.get(a, 0) / 3600:.2f}")
    if "A" in A:
        for a in [a for a in ("A0", "As", "Aw") if a in A]:          # ablations of A / the averaged winner: reported, not in the Holm family
            keys = [k for k, y in A[a].items() if y["status"] == "open" and k in A["A"]]
            x = [passk(256, A[a][k]["c"], 128) for k in keys]; z = [passk(256, A["A"][k]["c"], 128) for k in keys]
            d = [u - v for u, v in zip(x, z) if abs(u - v) > 1e-12]
            na = sum(1 for k in keys if A[a][k]["c"] > 0 and A["A"][k]["c"] == 0); nb = sum(1 for k in keys if A[a][k]["c"] == 0 and A["A"][k]["c"] > 0)
            print(f"{a} vs A (ablation): n={len(keys)} sum diff coverage {sum(x) - sum(z):+.2f}, Wilcoxon p={wilcoxon(d).pvalue if d else 1.0:.4f}; "
                  f"provable only-{a}:only-A {na}:{nb} sign p={binomtest(na, na + nb).pvalue if na + nb else 1.0:.4f}")
        ps = []
        for a in [a for a in ("B", "C", "D", "E") if a in A]:
            keys = [k for k, y in A[a].items() if isopen(y) and k in A["A"]]
            x = [passk(256, A[a][k]["c"], 128) for k in keys]; z = [passk(256, A["A"][k]["c"], 128) for k in keys]
            d = [u - v for u, v in zip(x, z) if abs(u - v) > 1e-12]
            p = wilcoxon(d).pvalue if len(d) >= 1 else 1.0
            na = sum(1 for k in keys if A[a][k]["c"] > 0 and A["A"][k]["c"] == 0); nb = sum(1 for k in keys if A[a][k]["c"] == 0 and A["A"][k]["c"] > 0)
            ps.append((a, p, sum(x) - sum(z), na, nb, binomtest(na, na + nb).pvalue if na + nb else 1.0, len(keys)))
        ps.sort(key=lambda r: r[1]); m = len(ps); adj = []; run = 0
        for i, r in enumerate(ps):
            run = max(run, min(1.0, (m - i) * r[1])); adj.append(run)
        for r, pa in zip(ps, adj):
            print(f"{r[0]} vs A: n={r[6]} sum diff coverage {r[2]:+.2f}, Wilcoxon p={r[1]:.4f} (Holm {pa:.4f}); provable only-{r[0]}:only-A {r[3]}:{r[4]} sign p={r[5]:.4f}")


def sweeppick():
    """Pre-fixed LR rule (launch.sh header, fixed 31 Dec 20:58 EST before any sweep result). Per RL arm, pooled over the 4 set-aside
    boards: the LR with the most fold-1 open lemmas verified in 64 samples; ties -> higher mean pass@1 on the set-aside boards'
    held-out verified lemmas (64 samples); ties -> higher mean training reward over the last third of steps; ties -> 3e-5.
    Reads sweep_attack.jsonl (arms C@1e-5 ...) and the sweep runs' steps.jsonl copied to runs/bp/rt/E0/sw/{arm}_t{t}_lr{lr}/."""
    A = collections.defaultdict(dict)
    for y in jl(f"{OUT}/sweep_attack.jsonl"):
        if not y.get("infra"): A[y["arm"]][(y["tid"], y["lemma"])] = y
    out = {}
    for arm in ("C", "D"):
        rows = []
        for lr in ("1e-5", "3e-5", "1e-4"):
            R = A.get(f"{arm}@{lr}", {}); op = [y for y in R.values() if y["status"] == "open"]; ho = [y for y in R.values() if y["heldout"]]
            rew = []
            for t in SETASIDE:
                S = jl(f"{OUT}/sw/{arm}_t{t}_lr{lr}/steps.jsonl"); S = S[len(S) - len(S) // 3:] if len(S) >= 3 else S
                for st in S:
                    for g in st["groups"]: rew.append(g["c"] / 16)
            r = dict(lr=lr, n_open=len(op), open_verified=sum(y["c"] > 0 for y in op), n_held=len(ho),
                     held_pass1=sum(y["c"] / y["n"] for y in ho) / max(1, len(ho)), reward=sum(rew) / max(1, len(rew)), pref=lr == "3e-5")
            rows.append(r); print(arm, r, flush=True)
        best = max(rows, key=lambda r: (r["open_verified"], round(r["held_pass1"], 9), round(r["reward"], 9), r["pref"]))
        out[arm] = best["lr"]; print(f"{arm}: chosen lr {best['lr']}", flush=True)
    json.dump(out, open(f"{OUT}/sweep_pick.json", "w")); return out


def rltask():
    """RL task files: per theorem and fold f, every lemma except the held-out verified ones and the open lemmas of fold 1-f
    (kind 'open' for fold-f open lemmas, else 'train'). -> runs/bp/rt/E0/rl/t{tid}_f{f}.json"""
    Bd = load_boards(); os.makedirs(f"{OUT}/rl", exist_ok=True)
    for tid, b in Bd.items():
        for f in (0, 1):
            L = [dict(name=x["name"], stmt=x["stmt"], ctx=x["ctx"], prompt=x["prompt"], kind="open" if x["status"] == "open" else "train")
                 for x in b["lemmas"] if not x["heldout"] and not (x["status"] == "open" and x["fold"] != f)]
            json.dump(dict(tid=tid, fold=f, lemmas=L), open(f"{OUT}/rl/t{tid}_f{f}.json", "w"))
    print("rl tasks", len(Bd) * 2)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "boards": boards(final_only="--all" not in sys.argv)
    elif mode == "pairs": pairs()
    elif mode == "check": selftest()
    elif mode == "attack": attack(sys.argv[2])
    elif mode == "report": report()
    elif mode == "rltask": rltask()
    elif mode == "sweeppick": sweeppick()
    else: print("unknown mode"); sys.exit(2)
