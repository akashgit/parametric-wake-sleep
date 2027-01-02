"""Blueprint wake-sleep: can Opus + a trainable prover prove a region of the RH development from its statements,
and does sleeping the prover on verified proofs make the system compound?

Region = a folder of the readable edition. Every definition and theorem statement is given; every proof is hidden.
Files are processed in import order. For each theorem T of file F:
  context = F up to T with earlier proofs replaced by `sorry` (+ up to 12 retrieved statements of earlier region files);
  OPUS (shared by both arms, so it is also the Opus-alone baseline): up to R rounds, each followed by a Lean check;
  each ARM's prover samples N proofs, checked in ONE Lean compile (candidates renamed T_bpc{i}).
Arms: `frozen` (base prover, never trained) and `sleep` (after every SLEEP_EVERY newly verified proofs, LoRA-train the base
prover on ALL verified proofs so far, from any source, and swap the served model).
The system calls Opus only when its prover fails, so the prover's solve rate per file is the share of the work it takes over.

    python bpwake.py RUN REGION [--n 8] [--rounds 2] [--sleep-every 40] [--files K]
state: runs/bp/RUN/{tasks.json, opus.jsonl, frozen.jsonl, sleep.jsonl, sleeps.jsonl}
"""
import concurrent.futures as cf, contextlib, random, fcntl, json, math, os, re, subprocess, sys, threading, time, urllib.request, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import subtree as S
from flatten import blocks, split_decl as _split_decl, HDR, OPEN, CLOSE
import probe as P

KW = re.compile(r"(?<![\w.'])(?:let|have)\s")
def split_decl(block):
    """flatten.split_decl, but a `:=` that belongs to a `let`/`have` inside the statement does not end the statement."""
    lines = block.split("\n")
    k = next((j for j, l in enumerate(lines) if HDR.match(l)), None)
    if k is None: return None
    head = "\n".join(lines[:k]); rest = "\n".join(lines[k:])
    m = HDR.match(rest); pre = head + ("\n" if head else "") + rest[:m.end()]; s = rest[m.end():]
    depth = pending = 0; i = 0
    while i < len(s):
        c = s[i]
        if c in OPEN: depth += 1
        elif c in CLOSE: depth -= 1
        elif s.startswith("--", i):
            j = s.find("\n", i); i = len(s) if j < 0 else j; continue
        elif depth == 0 and KW.match(s, i) and (i == 0 or not (s[i - 1].isalnum() or s[i - 1] in "_.'")): pending += 1
        elif depth == 0 and s.startswith(":=", i):
            if pending: pending -= 1
            else: return pre, s[:i], s[i + 2:]
        i += 1
    return None

def elide(prefix_blocks):
    out = []
    for b in prefix_blocks:
        sd = split_decl(b)
        out.append(sd[0] + sd[1].rstrip() + " := by\n  sorry" if sd else b.rstrip())
    return "\n\n".join(out)

def extract(out, name):
    cbs = re.findall(r"```lean4?\n(.*?)```", out, re.S)
    if not cbs: return None
    for b in reversed(blocks(cbs[-1])):
        sd = split_decl(b)
        if sd and re.search(r"(?:theorem|lemma)\s+" + re.escape(name) + r"\b", sd[0]): return sd[2]
    return None

ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
GRH_LOCAL = os.path.join(S.GRH, "src")   # local copy of the readable edition (the driver hides proofs from the models)
GPU = "wsp2.minic"
ARMS = {   # name -> served model; sleeping arms also say where they train and what they start from
    "frozen": dict(url="http://localhost:8301/v1", model="bpfrozen"),
    "sleep": dict(url="http://localhost:8302/v1", model="bpsleep", host="wsp2.minic", gpu=1, port=8302, base="models/DeepSeek-Prover-V2-7B"),
    "study": dict(url="http://localhost:8303/v1", model="bpstudy"),
    "studysleep": dict(url="http://localhost:8304/v1", model="bpstudysleep", host="wsp3.minic", gpu=1, port=8304, base="studied"),
}
NOCOT = ("Complete the following Lean 4 code. The earlier declarations are given facts (their proofs are elided with `sorry`); "
         "prove only the final theorem `{name}`.\n\n```lean4\n{code}\n```\n\n"
         "Output the final theorem `{name}` with its complete proof (no `sorry`) in one ```lean4 code block.")
OPUS_BRIEF = """You are proving one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. Below: the file up to the theorem (earlier proofs elided as `sorry`; you may use every earlier statement), and statements from other files of this part of the development that may help (they are available by name).

Write a complete proof. Rules: no `sorry`, `admit`, `native_decide` or new axioms; do not change the statement. Output exactly one ```lean4 code block containing the theorem with its proof (the statement line(s) followed by `:= by ...` or a term)."""
SSH = ["ssh", "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/pc/ssh-%C", "-o", "ControlPersist=600", "-o", "ServerAliveInterval=30"]


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


@contextlib.contextmanager
def slot(n=int(os.environ.get("BP_SLOTS", 40))):
    """Own pool of remote Lean slots, separate from the H13 runs' 16."""
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    while True:
        for i in range(n):
            f = open(f"/tmp/pc/locks/bplean_{S.REMOTE.split('.')[0]}_{i}", "w")    # one pool per Lean host: BP_SLOTS caps each machine separately
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: f.close(); continue
            try: yield i
            finally: fcntl.flock(f, fcntl.LOCK_UN); f.close()
            return
        time.sleep(2)


# Memory: `lean -M` alone did not hold (27 GB checks seen) and `ulimit -d` breaks heavy files even at 48 GB (Lean reserves far more address
# space than it uses). A watchdog on each Lean host (scripts/lean_watchdog.sh) kills a check above 20 GB of anonymous memory and leaves
# $f.memkill, reported below as "excessive memory" so the candidate fails as a memory hog (not INFRA).
CRASH = re.compile(r"INTERNAL PANIC|libc\+\+abi: terminating|failed to create thread|Stack overflow detected")
LEAN_MEM = int(os.environ.get("LEAN_MEM", 16000))
LEAN_J = int(os.environ.get("LEAN_THREADS", 2))   # `lean -j`: without it each check ran ~100 threads (LEAN_NUM_THREADS is ignored); wsp/wsp2/wsp3 share one node   # MB per Lean check: a runaway candidate aborts (memory_exception) instead of OOM-killing its neighbours


SSH_FAIL = re.compile(r"mux_client|Session open refused|Rate limit|Connection closed|Connection reset|kex_exchange|ssh: connect")


def _remote(i, cmd, timeout, stdin=None):
    """S.remote over one ssh control connection per group of 8 Lean slots (was 4). With a single connection per host, sshd's MaxSessions
    (10) refused the 11th concurrent check ("Session open refused"), which surfaced as INFRA failures."""
    ssh = [f"ControlPath=/tmp/pc/ssh-%C-h{i // 8}" if x.startswith("ControlPath=") else x for x in S.SSH]   # 8 slots per master (MaxSessions 10); fewer masters = fewer proxy connects (minic rate limit, 29 Dec)
    return subprocess.run(ssh + [S.REMOTE, S.RENV + cmd], input=stdin, capture_output=True, timeout=timeout)


def lean(src):
    """Compile src in the remote base project. -> (returncode, combined output)."""
    with slot() as i:
        for attempt in range(6):
            t0 = time.time()
            try:
                r = _remote(i, f'cd {S.RBASE}/grh && f=$(mktemp /tmp/bpXXXXXX.lean) && cat > $f && timeout -s KILL 1180 lake env lean -M {LEAN_MEM} -j {LEAN_J} $f; rc=$?; [ -f $f.memkill ] && echo "excessive memory (watchdog killed this check)"; rm -f $f $f.memkill; exit $rc', 1200, src.encode())
                out = (r.stdout + r.stderr).decode(errors="replace"); rc = r.returncode
                if rc == 255 and attempt < 5 and not re.search(r":\d+:\d+: (error|warning)", out):   # ssh's own failure (no Lean output): retry. Lean itself can exit 255 (seen 28 Dec: 15-34 min checks retried for hours)
                    with open("/tmp/pc/logs/ssh255.log", "a") as lf: lf.write(f"{time.strftime('%H:%M:%S')} {S.REMOTE} slot {i} attempt {attempt} after {time.time() - t0:.0f}s: {out[-150:]!r}\n")
                    time.sleep(random.uniform(10, 30) * (attempt + 1)); continue     # jittered backoff: immediate retries fed a proxy rate-limit storm (29 Dec 14:20-15:40)
                if rc == 137 and time.time() - t0 > 1150: out += "\nexcessive time (remote timeout, 1180 s)"   # killed by `timeout`: a hopeless candidate, not INFRA
                if rc == 0 and CRASH.search(out): rc = 99        # Lean can crash (e.g. out of memory under ulimit) and still exit 0
                return rc, out
            except subprocess.TimeoutExpired: return 1, "error: timeout"
            except Exception as e: err = str(e); time.sleep(10)
        return 1, f"error: ssh {err}"


# ---------- tasks ----------
def region_files(region):
    files = sorted(os.path.relpath(os.path.join(d, f), GRH_LOCAL) for d, _, fs in os.walk(os.path.join(GRH_LOCAL, region)) for f in fs if f.endswith(".lean"))
    mod = {f[:-5].replace("/", "."): f for f in files}
    deps = {f: [mod[m] for m in re.findall(r"^import\s+(\S+)", open(os.path.join(GRH_LOCAL, f)).read(), re.M) if m in mod] for f in files}
    order, seen = [], set()
    def visit(f):
        if f in seen: return
        seen.add(f); [visit(d) for d in deps[f]]; order.append(f)
    [visit(f) for f in files]
    return order


def build_tasks(region):
    tasks = []
    for f in region_files(region):
        B = blocks(open(os.path.join(GRH_LOCAL, f)).read())
        for i, b in enumerate(B):
            sd = split_decl(b)
            if not sd: continue
            m = re.search(r"(?:theorem|lemma)\s+(\S+)", sd[0])
            if not m: continue
            tasks.append(dict(file=f, idx=i, name=m.group(1), stmt=sd[0] + sd[1].rstrip(), size_orig=S.size(sd[2])))
    return tasks


IDS = re.compile(r"[A-Za-z_][A-Za-z0-9_'.]*")
def retrieve(t, tasks, files_before, k=12):
    """BM25-ish: statements of theorems in earlier region files, ranked by identifier overlap with T's statement."""
    q = collections.Counter(x.split(".")[-1] for x in IDS.findall(t["stmt"]) if len(x) > 2)
    pool = [u for u in tasks if u["file"] in files_before]
    df = collections.Counter(x for u in pool for x in set(y.split(".")[-1] for y in IDS.findall(u["stmt"])))
    N = max(1, len(pool))
    def score(u):
        ids = collections.Counter(y.split(".")[-1] for y in IDS.findall(u["stmt"]))
        return sum(math.log(1 + N / (1 + df[x])) * min(q[x], ids[x]) for x in q if x in ids)
    best = sorted(pool, key=score, reverse=True)[:k]
    return [re.sub(r"/--.*?-/\s*", "", u["stmt"], flags=re.S).strip() for u in best if score(u) > 0]


def context(t, tasks, order, ctx=6000):
    B = blocks(open(os.path.join(GRH_LOCAL, t["file"])).read())
    prefix = elide(B[:t["idx"]])
    before = set(order[:order.index(t["file"])])
    ret = retrieve(t, tasks, before)
    lib = ("/-- Statements from other files of this part of the development (available by name):\n" + "\n\n".join(ret) + "\n-/\n\n") if ret else ""
    return prefix, lib


def check(t, prefix, proofs):
    """Batch-compile all candidates once, then confirm passing ones ALONE (a candidate can swallow the rest of the file,
    e.g. with an unterminated comment, which would make later candidates look clean). -> list of (ok, error_text)."""
    head = prefix + "\n\n"; first = head.count("\n") + 1; blks = {}
    for i, p in enumerate(proofs):
        if p is None or S.BANNED.search(S.strip_comments(p)): continue
        stmt = re.sub(r"((?:theorem|lemma)\s+)" + re.escape(t["name"]) + r"(?![\w'.])", r"\g<1>" + t["name"] + f"_bpc{i}", t["stmt"], count=1)
        blks[i] = stmt + " :=" + p.rstrip() + "\n\n"
    res = [(False, "banned/none")] * len(proofs)
    if not blks: return res
    def run(ids):
        src, ranges, line = head, [], first
        for i in ids:
            src += blks[i]; ranges.append((i, line, line + blks[i].count("\n") - 1)); line += blks[i].count("\n")
        rc, out = lean(src)
        if out == "error: timeout" or out.startswith("error: ssh"): return None, out, []
        errs = [(int(m.group(1)), m.group(0)) for m in re.finditer(r":(\d+):\d+: error[^\n]*", out)]
        if rc != 0 and not errs: return None, f"lean exited {rc} without errors (killed?): " + out[-200:], []   # e.g. OOM-killed: never a pass
        sw = [int(m.group(1)) for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", out)]
        return {i: ([e for l, e in errs if a <= l <= b], [l for l in sw if a <= l <= b]) for i, a, b in ranges}, out, errs
    def split(ids):            # a batch that died (memory cap hit, or killed) is halved until the culprit is alone
        r, out, errs = run(ids)
        if r is not None: return r, out, errs
        if len(ids) == 1:
            if re.search(r"memory_exception|excessive memory|out of memory|excessive time", out): return {ids[0]: (["memory limit exceeded"], [])}, out, []
            return None, out, []
        if "excessive time" in out and len(ids) > 2:     # a batch killed at the 1180 s cap: halving would re-run the slow candidate
            with cf.ThreadPoolExecutor(len(ids)) as ex:  # log2(n) more times (hours for one step); check each candidate alone, in parallel
                parts = list(ex.map(lambda i: split([i]), ids))
            if any(p[0] is None for p in parts): return None, next(p[1] for p in parts if p[0] is None), []
            return {k: v for p in parts for k, v in p[0].items()}, "".join(p[1] for p in parts), []
        h = len(ids) // 2; ra, oa, ea = split(ids[:h]); rb, ob, eb = split(ids[h:])
        if ra is None or rb is None: return None, (oa if ra is None else ob), []
        return {**ra, **rb}, oa + ob, []
    ids = list(blks)
    r, out, errs = split(ids)
    if r is None: return [(False, "INFRA: " + out[-200:])] * len(proofs)
    for i in ids:
        e, w = r[i]; res[i] = (not e and not w, "; ".join(e)[:800] if e else ("uses sorry" if w else ""))
    passing = sorted((i for i in ids if res[i][0]), key=lambda i: S.size(proofs[i]))
    confirmed = 0
    for i in passing:
        if confirmed >= 2: res[i] = (False, "not confirmed (enough passes)"); continue
        r1, out1, errs1 = run([i])
        if r1 is None and re.search(r"memory_exception|excessive memory|out of memory|excessive time", out1): res[i] = (False, "memory limit exceeded when checked alone"); continue
        if r1 is None: return [(False, "INFRA: confirm run died: " + out1[-200:])] * len(proofs)   # never a failure of the proof (was: lost passes)
        ok1 = not errs1 and not r1[i][1]     # run() returns None unless Lean exited cleanly or reported errors
        res[i] = (ok1, "" if ok1 else "failed when checked alone: " + ("; ".join(e for _, e in errs1)[:300] if r1 is not None else out1[-100:]))
        confirmed += ok1
    if not passing and len(ids) == 1 and errs and not r[ids[0]][0]:   # single candidate with errors outside its range
        res[ids[0]] = (False, "; ".join(e for _, e in errs)[:800])
    return res


# ---------- generation ----------
_puse = threading.local()     # token usage of this thread's last prover call: generated tokens (all n samples) and prompt tokens


# PROVER_TOP1_SHARE (1 Jan 2027, for runs started after it; default 0 = unchanged): this share of every prover call's n samples is drawn at
# top_p 1.0, the rest at 0.95, for every arm and server alike (same share, same sample budget for base and trained provers). The
# independent review found the rare first move of the t40 proof cut by nucleus sampling at 0.95; an unconfirmed lead, not a fix.
TOP1_SHARE = float(os.environ.get("PROVER_TOP1_SHARE", "0"))


def top1_split(n):
    """-> [(count, top_p), ...] summing to n."""
    k = min(n, round(TOP1_SHARE * n))
    return [(c, p) for c, p in ((k, 1.0), (n - k, 0.95)) if c]


def prover(arm, prompt, n):
    if TOP1_SHARE > 0:
        outs, gen, pt = [], 0, 0
        for c, p in top1_split(n):
            outs += _prover(arm, prompt, c, p); u = getattr(_puse, "last", None) or {}; gen += u.get("gen", 0); pt = max(pt, u.get("prompt", 0))
        _puse.last = dict(gen=gen, prompt=pt)
        return outs
    return _prover(arm, prompt, n, 0.95)


def _prover(arm, prompt, n, top_p):
    url, model = ARMS[arm]["url"], ARMS[arm]["model"]
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": prompt}], n=n, temperature=1.0, top_p=top_p, max_tokens=ARMS[arm].get("max_tokens", 6000))).encode()
    for attempt in range(20):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=1800))
            _puse.last = dict(gen=(r.get("usage") or {}).get("completion_tokens", 0), prompt=(r.get("usage") or {}).get("prompt_tokens", 0))
            return [c["message"]["content"] or "" for c in r["choices"]]
        except Exception: time.sleep(30)   # server swapping after a sleep, or tunnel drop
    return [""] * n


OPUS_LEDGER = os.path.join(ROOT, "runs/opus_ledger.jsonl")    # one line per Opus call: cost (Claude Code's total_cost_usd), tokens, tag
OPUS_BUDGET = os.path.join(ROOT, "runs/opus_budget.json")     # {"since": ISO time, "cap_usd": N}: experiments stop when the ledger passes the cap
_olock = threading.Lock()


def opus_spent():
    b = json.load(open(OPUS_BUDGET)) if os.path.exists(OPUS_BUDGET) else {"since": "", "cap_usd": float("inf")}
    tot = 0.0
    if os.path.exists(OPUS_LEDGER):
        for l in open(OPUS_LEDGER):
            try: r = json.loads(l)
            except ValueError: continue
            if r["t"] >= b["since"]: tot += r.get("cost", 0)
    return tot, b["cap_usd"]


_ouse = threading.local()     # usage of this thread's last Opus call (context tokens re-read, output tokens, cost)


def opus(prompt, effort=None):
    """One Opus call through `claude -p` (no tools). Effort: arg, else env OPUS_EFFORT, else runs/opus_effort, else the user's setting (xhigh).
    Every call is logged with its cost; when the budget is spent the whole process stops (os._exit(3))."""
    ef = os.path.join(ROOT, "runs/opus_effort")           # a file so the effort of already-queued jobs can be changed without restarting them
    effort = effort or os.environ.get("OPUS_EFFORT") or (open(ef).read().strip() if os.path.exists(ef) else None) or None
    spent, cap = opus_spent()
    if spent >= cap:
        print(f"OPUS BUDGET EXHAUSTED: ${spent:.2f} of ${cap:.0f}; stopping", flush=True); os._exit(3)
    # --strict-mcp-config: no MCP servers from the user config (31 Dec: Opus asked for MCP browser tools, was denied, and calls hung past the 900 s kill, unledgered)
    cmd = ["claude", "-p", prompt, "--model", "opus", "--tools", "", "--strict-mcp-config", "--output-format", "json"] + (["--effort", effort] if effort else [])
    for attempt in range(2):
        try: r = subprocess.run(cmd, capture_output=True, text=True, cwd="/tmp", stdin=subprocess.DEVNULL, timeout=900)
        except subprocess.TimeoutExpired: continue
        try: j = json.loads(r.stdout)
        except ValueError: j = {}
        if j:
            u = j.get("usage") or {}
            rec = dict(t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), cost=j.get("total_cost_usd", 0), effort=effort or "default",
                       out=u.get("output_tokens", 0), cw=u.get("cache_creation_input_tokens", 0), cr=u.get("cache_read_input_tokens", 0),
                       inp=u.get("input_tokens", 0), tag=os.environ.get("OPUS_TAG", os.path.basename(sys.argv[0]) + ":" + ":".join(sys.argv[2:3])))
            with _olock, open(OPUS_LEDGER, "a") as f: f.write(json.dumps(rec) + "\n")
            _ouse.last = dict(ctx=rec["inp"] + rec["cw"] + rec["cr"], out=rec["out"], cost=round(rec["cost"], 4))
            if hasattr(_ouse, "all"): _ouse.all.append(_ouse.last)   # every billed attempt, incl. internal retries (callers reset _ouse.all = [])
        if r.returncode == 0 and not j.get("is_error") and (j.get("result") or "").strip(): return j["result"]
        time.sleep(20)
    return ""


def opus_task(t, prefix, lib, rounds):
    code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
    hist = []; att = []      # att: every failed attempt with Lean's errors (training data for a repair module)
    use = []                 # per round: context tokens Opus read, output tokens it wrote, cost (the price of retrying in context)
    for r in range(rounds):
        _ouse.last = None; out = opus(prompt + "".join(hist)); use.append(_ouse.last)
        p = extract(out, t["name"])
        ok, err = check(t, prefix, [p])[0]
        if ok: return dict(ok=True, proof=p, rounds=r + 1, att=att, use=use)
        if err.startswith("INFRA"): return dict(ok=False, why=err, rounds=r + 1, att=att, use=use)
        att.append(dict(proof=p, err=(err or "no proof found")[:3000]))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    return dict(ok=False, why=err[:400], rounds=rounds, att=att, use=use)


def prover_task(arm, t, prefix, lib, n):
    prompt = NOCOT.format(name=t["name"], code=(lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry")[-8000:])
    outs = prover(arm, prompt, n)
    proofs = [extract(o, t["name"]) for o in outs]
    res = check(t, prefix, proofs)
    good = [proofs[i] for i, (ok, _) in enumerate(res) if ok]
    infra = any(e.startswith("INFRA") for _, e in res)
    return dict(ok=bool(good), proof=min(good, key=S.size) if good else None, npass=len(good), infra=infra,
                why="" if good else (res[0][1] if res else "")[:300], prompt=prompt)


# ---------- sleep ----------
def sleep(arm, run_dir, k, data):
    """LoRA-train the arm's starting prover on all verified proofs so far, merge, and serve it in place of the arm's model."""
    c = ARMS[arm]; host, name = c["host"], c["model"]
    path = f"{run_dir}/sleep_data_{arm}_{k}.jsonl"
    with open(path, "w") as f:
        for d in data: f.write(json.dumps(d) + "\n")
    rd = f"/scratch/bp/run/{os.path.basename(run_dir)}_{arm}"
    subprocess.run(SSH + [host, f"mkdir -p {rd}"], check=True)
    subprocess.run(["scp", "-q", path, f"{host}:{rd}/data_{k}.jsonl"], check=True)
    stop = (f"pkill -f 'served-model-name [{name[0]}]{name[1:]} '; "      # by name: the pid file may be stale; [x] so pkill cannot match this shell
            f"for i in $(seq 120); do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i {c['gpu']}); [ $m -lt 3000 ] && break; sleep 5; done; ")
    cmd = (f"cd /scratch/bp && ({stop}"
           f"CUDA_VISIBLE_DEVICES={c['gpu']} ~/wsp/.venv/bin/python train_bp.py {c['base']} {rd}/data_{k}.jsonl {rd}/m{k} > {rd}/train_{k}.log 2>&1; "
           f"M={rd}/m{k}; [ -f $M/config.json ] || M=$(cat {rd}/current 2>/dev/null || echo {c['base']}); echo $M > {rd}/current; "
           f"[ -n \"$(cat {rd}/prev 2>/dev/null)\" ] && [ \"$(cat {rd}/prev)\" != \"$M\" ] && rm -rf $(cat {rd}/prev); echo $M > {rd}/prev; "
           f"bash serve_bp.sh {c['gpu']} {c['port']} {name} $M)")
    t0 = time.time(); subprocess.run(SSH + [host, cmd], capture_output=True, text=True)
    for i in range(90):
        try: urllib.request.urlopen(c["url"] + "/models", timeout=10); break
        except Exception: time.sleep(20)
    log = subprocess.run(SSH + [host, f"tail -3 {rd}/train_{k}.log"], capture_output=True, text=True).stdout
    return dict(arm=arm, k=k, n=len(data), secs=round(time.time() - t0), log=log[-400:])


def main():
    run, region = sys.argv[1], sys.argv[2]
    n, rounds, every = arg("--n", 8), arg("--rounds", 2), arg("--sleep-every", 40)
    rd = f"{ROOT}/runs/bp/{run}"; os.makedirs(rd, exist_ok=True)
    if not os.path.exists(f"{rd}/tasks.json"): json.dump(build_tasks(region), open(f"{rd}/tasks.json", "w"))
    tasks = json.load(open(f"{rd}/tasks.json")); order = region_files(region)
    if "--files" in sys.argv: order = order[:arg("--files", 0)]; tasks = [t for t in tasks if t["file"] in order]
    key = lambda t: f"{t['file']}::{t['name']}"
    def load(p): return {json.loads(l)["key"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
    arms = arg("--arms", "frozen,sleep").split(","); opus_src = arg("--opus-from", "")
    for i, a in enumerate(arms):          # "name@port": an already-served model on localhost:port
        if "@" in a: n_, port = a.split("@"); ARMS[n_] = dict(url=f"http://localhost:{port}/v1", model=n_); arms[i] = n_
    opus_path = f"{ROOT}/runs/bp/{opus_src}/opus.jsonl" if opus_src else f"{rd}/opus.jsonl"
    done = {a: load(f"{rd}/{a}.jsonl") for a in arms}; done["opus"] = load(opus_path)
    lock = threading.Lock()
    def write(a, rec):
        with lock:
            done[a][rec["key"]] = rec
            with open(f"{rd}/{a}.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    sfile = lambda a: f"{rd}/sleeps.jsonl" if a == "sleep" else f"{rd}/sleeps_{a}.jsonl"
    sleeps = {a: ([json.loads(l) for l in open(sfile(a))] if os.path.exists(sfile(a)) else []) for a in arms if "host" in ARMS[a]}
    print(f"{len(tasks)} theorems in {len(order)} files; arms {arms}; opus from {opus_path}; done " + " ".join(f"{a} {len(done[a])}" for a in done), flush=True)

    ex_opus = cf.ThreadPoolExecutor(arg("--opus-par", 16)); ex_prov = cf.ThreadPoolExecutor(arg("--prov-par", 16))
    def do_opus(t, prefix, lib):   # never let an exception lose a task: the file loop waits for every result
        try: r = opus_task(t, prefix, lib, rounds)
        except Exception as e: r = dict(ok=False, why=f"EXC: {type(e).__name__}: {e}"[:300], rounds=0)
        write("opus", dict(key=key(t), file=t["file"], name=t["name"], size_orig=t["size_orig"], **r))
    def do_prov(arm, t, prefix, lib):
        try: r = prover_task(arm, t, prefix, lib, n); r.pop("prompt")
        except Exception as e: r = dict(ok=False, proof=None, npass=0, infra=True, why=f"EXC: {type(e).__name__}: {e}"[:300])
        write(arm, dict(key=key(t), file=t["file"], name=t["name"], size_orig=t["size_orig"], sleeps=len(sleeps.get(arm, [])), **r))
    opus_futs = []
    ctxs = {}
    for t in tasks: ctxs[key(t)] = context(t, tasks, order)
    for t in tasks:     # Opus runs ahead through the whole region (it does not depend on the arms)
        if not opus_src and key(t) not in done["opus"]: opus_futs.append(ex_opus.submit(do_opus, t, *ctxs[key(t)]))
    for fi, f in enumerate(order):
        ft = [t for t in tasks if t["file"] == f]
        futs = [ex_prov.submit(do_prov, a, t, *ctxs[key(t)]) for t in ft for a in arms if key(t) not in done[a]]
        for fu in futs: fu.result()
        # wait for Opus on this file before deciding on sleep (its verified proofs are training data)
        deadline = time.time() + (arg("--opus-wait", 900) if futs else 0)    # a slow Opus straggler must not block the region; late results feed later sleeps; a resumed, already-finished file does not wait
        while any(key(t) not in done["opus"] for t in ft) and time.time() < deadline:
            time.sleep(10)
            if opus_src: done["opus"] = load(opus_path)
        s = lambda a: sum(done[a].get(key(t), {}).get("ok", False) for t in ft)
        print(f"[{fi+1}/{len(order)}] {f}: {len(ft)} thms | " + " ".join(f"{a} {s(a)}" for a in ["opus"] + arms) + " | sleeps " + str({a: len(v) for a, v in sleeps.items()}), flush=True)
        files_so_far = set(order[:fi + 1])
        verified = {}
        for a in arms + ["opus"]:
            for r in done[a].values():
                if r["ok"] and r["file"] in files_so_far and r.get("proof"):
                    if r["key"] not in verified or S.size(r["proof"]) < S.size(verified[r["key"]]): verified[r["key"]] = r["proof"]
        for a in sleeps:
            if any(x.get("after_file", 0) >= fi + 1 for x in sleeps[a]): continue      # resumed run: this sleep already happened
            last_n = sleeps[a][-1]["n"] if sleeps[a] else 0
            if len(verified) - last_n >= every and fi + 1 < len(order):
                bykey = {key(t): t for t in tasks}; data = []
                for k2, p in verified.items():
                    t = bykey[k2]; prompt = NOCOT.format(name=t["name"], code=(ctxs[k2][1] + ctxs[k2][0] + "\n\n" + t["stmt"] + " := by\n  sorry")[-8000:])
                    data.append(dict(prompt=prompt, response=f"```lean4\n{t['stmt']} :={p.rstrip()}\n```"))
                info = sleep(a, rd, len(sleeps[a]) + 1, data); info["after_file"] = fi + 1; sleeps[a].append(info)
                with open(sfile(a), "a") as fo: fo.write(json.dumps(info) + "\n")
                print(f"  SLEEP {a} {info['k']}: {info['n']} proofs, {info['secs']}s | {info['log'][-150:]!r}", flush=True)
    for fu in opus_futs: fu.result()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
