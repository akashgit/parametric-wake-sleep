"""The full round trip (paper Algorithm 1; Sec. E2 and Appendix A), built on fps.py's boards, plans, coach, assembly and strict audit.
Works on FATE standalone problems (items with kind "fate": name, stmt, prefix) and on RH-Lean boards left by an earlier fps.py run
(--from-board runs/bp/fps/A/loop: the theorem's tree and prover records are copied, plus E0's verified proofs with --e0-proofs).

Arms (state in runs/bp/e2/NAME/ARM/):
  L   the full graph. Trunk: 3 frontier plans (FATE; an RH board keeps its plans), the prover attacks every open lemma. Then each round:
        1. train: re-fit the theorem's adapter from public weights with self-distillation (E0 recipe A: marginal weighting, context
           augmentation) on every verified prover proof, verified practice variant and verified GRPO rollout so far; in parallel, on
           another GPU, one GRPO round (E0 arm C, lr 1e-4, 0.5 GPU-h; verified lemmas as 'train', still-open ones as 'open'); its
           verified rollouts are re-checked and join the board;
        2. re-attack the still-open lemmas with the mixture base : self-distilled : GRPO = 1:1:1 per 16-sample chunk;
        3. disprove: 32 base samples on the negation of each open lemma; refuted lemmas are marked false and not attacked again;
        4. look again: the coach's prove / split / route on the blocking lemmas, plus FINISH (prove T from the verified lemmas, shown
           with their proofs) and PRACTICE (up to 4 easier variants of a stuck lemma, attacked by the prover; verified ones train it);
        5. attack the new lemmas and variants.
      GPU cap per problem (--gpu-cap 6 GPU-hours: GRPO + self-distillation + sampling): once used up, no more GRPO rounds.
      Frontier cap --budget-usd (8): a solve counts only if spend including the solving call is within the cap.
  R   the frontier model alone: fresh 4-attempt sessions with Lean feedback until the cap (FATE brief of S0; RH: fps.py retry).
Prover (swappable): --prover runs/bp/e2/prover.json
  {"model": "models/DeepSeek-Prover-V2-7B", "served": "e2base", "desc": "a small automated prover (a 7B model)", "max_tokens": 6000,
   "serve": {"wsp7": [[1, 8411], [2, 8412]]}, "train": {"wsp7": [3, 5, 6, 7]}, "grpo_lr": 1e-4, "grpo_hours": 0.5, "lora_r": 16}
  Servers run e2_serve.sh (vLLM with run-time LoRA loading); adapters trained on a host are loaded into that host's servers, so each
  theorem has a home host. Paths in "model" are relative to /scratch/bp on the GPU hosts.
Usage: OPUS_TAG=... LEAN_HOSTS_FILE=... python3 scripts/analysis/e2.py L NAME --items FILE --prover FILE [--budget-usd 8] [--rounds 20]
           [--n 64] [--par 3] [--gpu-cap 6] [--cap-usd X] [--from-board DIR --e0-proofs F1,F2]
       python3 scripts/analysis/e2.py R NAME --items FILE [--budget-usd 8] [--par 4]
       python3 scripts/analysis/e2.py dry NAME --items FILE [--from-board DIR]    (prompts only: no Opus, no GPU, no Lean)
       python3 scripts/analysis/e2.py report NAME
  trip  the round trip on E0's trained boards (arm T): start = the loop's board + every verified proof of the trained E0 arms
        (--e0-proofs) + E1 (ii)'s look if it ran (Opus's verified lemma proofs and its last compiling route); the prover families are
        the theorem's E0 adapters (prover.json "adapters": self-distilled = arm A, GRPO = arm C, PKPO = arm D, both folds), in equal
        parts per 16-sample chunk with the public base. Each round: disprove (32 base samples on the negation of every open lemma) ->
        look again (Lean's verdicts on the last answer shown) -> attack the new lemmas and variants (--n samples each) -> re-fit the
        self-distilled adapter (recipe A, from public weights) if new pieces were verified.
       OPUS_TAG=rt_trip LEAN_HOSTS_FILE=... python3 scripts/analysis/e2.py trip NAME --items FILE --prover FILE --from-board DIR
           --e0-proofs F1,F2,F3 [--budget-usd 8] [--rounds 12] [--n 128] [--par 13] [--cap-usd 110]"""
import collections, concurrent.futures as cf, fcntl, importlib.util, json, os, random, re, shutil, subprocess, sys, threading, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODE, NAME = sys.argv[1], sys.argv[2]
_argv = list(sys.argv)
_pass = [a for k in ("--n", "--plans", "--batch", "--cap-usd") if k in _argv for a in (k, _argv[_argv.index(k) + 1])]
sys.argv = ["fps.py", "loop", "_e2import", "--budget", "1000000000000"] + _pass
_sp = importlib.util.spec_from_file_location("fps", os.path.join(HERE, "fps.py")); F = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(F)
sys.argv = _argv
try: os.rmdir(os.path.join(F.B.ROOT, "runs/bp/fps/_e2import"))
except OSError: pass
B, T = F.B, F.T
sys.path.insert(0, HERE); import leanpool
leanpool.install(B)

D = os.path.join(B.ROOT, "runs/bp/e2", NAME); os.makedirs(D, exist_ok=True); F.D = D
uses = F.uses; jl = F.jl; lock = F.lock; W = F.W; log = F.log; THM = F.THM; BudgetStop = F.BudgetStop
BUDGET_USD = B.arg("--budget-usd", 8.0); ROUNDS = B.arg("--rounds", 20); N = F.N; CH = F.CH; GPU_CAP = B.arg("--gpu-cap", 6.0)
PROVER = json.load(open(B.arg("--prover", os.path.join(B.ROOT, "runs/bp/e2/prover.json")))) if MODE in ("L", "trip", "fin") else {}
PDESC = PROVER.get("desc", "a small automated prover (a 7B model)")
PY = PROVER.get("python", "$HOME/wsp/.venv/bin/python")
F.over = lambda arm, tid: F.SPENT[(arm, tid)]["cost"] >= BUDGET_USD          # the cap is in frontier dollars
F.MAXIT["L"] = 15


# ---------------------------------------------------------------- items: FATE standalone files, or fps.py's RH items
_tinfo_rh, _real_head_rh = F.tinfo, F.real_head
def tinfo(x):
    if x.get("kind") == "fate": return ("", x["prefix"], dict(name=x["name"], stmt=x["stmt"]), None)
    return _tinfo_rh(x)
def real_head(x): return x["prefix"] + "\n\n" if x.get("kind") == "fate" else _real_head_rh(x)
F.tinfo, F.real_head = tinfo, real_head


def _sub(s, a, b):
    assert a in s, a[:60]; return s.replace(a, b)


def brief(s, x):
    """fps.py's prompts speak of 'a large development you have never seen' and 'a 7B model'; adapt them to the item and the prover."""
    if x.get("kind") == "fate":
        s = s.replace("theorems of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen", "a standalone theorem stated in Lean 4 with Mathlib (Lean v4.35.0)")
        s = s.replace("one theorem of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen", "one standalone theorem stated in Lean 4 with Mathlib (Lean v4.35.0)")
        s = s.replace("(the file, the listed statements, Mathlib)", "(the file and Mathlib)")
    return s.replace("a small automated prover (a 7B model)", PDESC).replace("a small automated Lean prover (a 7B model)", PDESC.replace("automated prover", "automated Lean prover"))


# ---------------------------------------------------------------- trunk: frontier plans (FATE has no clean-round ladder)
def init_plans(th, R=0):
    x = th.x; arm, tid = th.arm, th.tid; lib, tp, t, r = tinfo(x); short = T.short(t["name"])
    if th.tt is None: th.tt = dict(plans=[], nodes={}, order={}, asm={}, plan_calls=[]); th.save()
    th.tt.setdefault("refuted", {}); th.tt.setdefault("variants", {})
    for k in range(len(th.tt["plan_calls"]), F.NPLANS):
        prev = "\n\n".join(f"-- plan {p['id']}:\n" + "\n".join(th.stmt(s) + " := by sorry" for s in p["steps"]) for p in th.plans())
        code = lib + tp + "\n\n" + t["stmt"] + " := by\n  sorry"
        prompt = brief(T.TEACH_BRIEF, x).replace("{short}", f"{short}_p{k}") + (F.DIFFERENT + "```lean4\n" + prev[-6000:] + "\n```\n\n" if prev else "\n\n") + "```lean4\n" + code[-30000:] + "\n```"
        hist = ""; rec = dict(k=k, ok=False, calls=0)
        for call in range(2):
            try: o = F.ocall(arm, tid, "plan", prompt + hist)
            except BudgetStop: rec["budget"] = True; break
            rec["calls"] += 1; steps, asm = T.parse_ladder(o, t)
            steps = [(nm, st) for nm, st in steps if T.short(nm).startswith(f"{short}_p{k}_step") and nm not in th.tt["nodes"]]
            ok, err = T.validate(tp, steps, t, asm) if steps else (False, "no steps named " + f"{short}_p{k}_stepN")
            rec.update(ok=ok, why=err[:300], n_steps=len(steps))
            if ok: th.add_plan(f"p{k}", "plan", steps, asm, R); break
            if err.startswith("INFRA"): break
            hist = T.REPAIR.format(err=err[:3000])
        th.tt["plan_calls"].append(rec); th.save()
        log(f"{arm} t{tid} plan p{k}: {'ok %d steps' % rec.get('n_steps', 0) if rec['ok'] else 'FAILED ' + rec.get('why', '')[:100]}")
        if rec.get("budget"): raise BudgetStop("budget during plan generation")


def from_board(th, src_dir, e0_files):
    """start an RH theorem from the board an earlier fps.py run left (tree + prover records), plus E0's verified proofs."""
    if th.tt is not None: return
    f = os.path.join(src_dir, "trees", f"{th.tid}.json"); th.tt = json.load(open(f)); th.tt.setdefault("refuted", {}); th.tt.setdefault("variants", {})
    th.tt["from_board"] = src_dir; th.save()
    for y in jl(os.path.join(src_dir, "res.jsonl")):
        if y["tid"] == th.tid: W(f"{th.A}/res.jsonl", dict(y, arm=th.arm, round=-1, carried=True))
    add = collections.defaultdict(list)
    for fn in [f for f in e0_files if f]:
        for y in jl(fn):
            if y.get("tid") != th.tid or y.get("arm") in (None, "base") or y.get("infra"): continue
            for p in y.get("proofs") or ([y["proof"]] if y.get("proof") else []):
                if p not in add[y["lemma"]]: add[y["lemma"]].append(p)
    for n, ps in add.items():
        if n in th.tt["nodes"]: W(f"{th.A}/res.jsonl", dict(arm=th.arm, round=-1, tid=th.tid, item=n, n=0, npass=len(ps), proofs=ps[:3], fails=[], carried="e0"))
    th.__init__(th.arm, th.x)


# ---------------------------------------------------------------- the prover: servers with run-time LoRA, training jobs on GPU hosts
BASEFAM = []; HOME = {}; _gl = threading.Lock()


def setup_servers():
    for h, lst in PROVER["serve"].items():
        for g, port in lst:
            k = f"{PROVER['served']}@{port}"
            try: ok = any(m["id"] == PROVER["served"] for m in json.load(urllib.request.urlopen(f"http://localhost:{port}/v1/models", timeout=10))["data"])
            except Exception: ok = False
            if ok: B.ARMS[k] = dict(url=f"http://localhost:{port}/v1", model=PROVER["served"], max_tokens=PROVER.get("max_tokens", 6000)); BASEFAM.append(k)
    if not BASEFAM: print("ABORT: no prover server", flush=True); sys.exit(2)
    log(f"prover servers: {BASEFAM}")


def home(tid):
    if str(tid) in PROVER.get("homes", {}): return PROVER["homes"][str(tid)]
    hs = sorted(h for h in PROVER["train"] if h in PROVER["serve"]); return hs[tid % len(hs)]


def remote(h, cmd, stdin=None, timeout=7200):
    r = subprocess.run(["ssh", "-o", "ServerAliveInterval=30", f"{h}.minic", cmd], input=stdin, capture_output=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).decode(errors="replace")


def train_gpu(h):
    """a free training GPU on host h (Mac-side lock file)."""
    os.makedirs("/tmp/pc/locks", exist_ok=True)
    while True:
        for g in PROVER["train"][h]:
            f = open(f"/tmp/pc/locks/e2train_{h}_{g}", "w")
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return g, f
            except OSError: f.close()
        time.sleep(10)


def load_adapter(h, name, path):
    """load a LoRA adapter into every server on host h (vLLM run-time loading); -> the B.ARMS keys that serve it."""
    keys = []
    for g, port in PROVER["serve"][h]:
        body = json.dumps(dict(lora_name=name, lora_path=path)).encode()
        for k in range(5):
            try:
                urllib.request.urlopen(urllib.request.Request(f"http://localhost:{port}/v1/load_lora_adapter", body, {"Content-Type": "application/json"}), timeout=300)
                break
            except Exception as e:
                if "already" in str(getattr(e, "read", lambda: b"")() or b"").lower(): break
                time.sleep(20)
        else: continue
        k_ = f"{name}@{port}"; B.ARMS[k_] = dict(url=f"http://localhost:{port}/v1", model=name, max_tokens=PROVER.get("max_tokens", 6000)); keys.append(k_)
    return keys


def unload_adapter(h, name):
    for g, port in PROVER["serve"][h]:
        try: urllib.request.urlopen(urllib.request.Request(f"http://localhost:{port}/v1/unload_lora_adapter", json.dumps(dict(lora_name=name)).encode(), {"Content-Type": "application/json"}), timeout=60)
        except Exception: pass


GPU = collections.defaultdict(float)        # GPU-seconds per (arm, tid): training, GRPO, sampling (generated tokens / measured rate)
GEN_RATE = B.arg("--gen-rate", 2000.0)      # generated tokens per GPU-second, for sampling time (vLLM, 7B, one H100; set per prover)


def gpu_add(arm, tid, kind, secs):
    with lock: GPU[(arm, tid)] += secs
    W(f"{D}/gpu.jsonl", dict(arm=arm, tid=tid, kind=kind, secs=round(secs, 1), t=time.strftime("%H:%M:%S")))


def load_gpu():
    for y in jl(f"{D}/gpu.jsonl"): GPU[(y["arm"], y["tid"])] += y["secs"]


def body(stmt): return re.sub(r"\s+", " ", re.sub(r"^.*?(?:theorem|lemma)\s+\S+", "", B.S.strip_comments(stmt), count=1, flags=re.S)).strip()
def response(stmt, proof): return f"```lean4\n{stmt} :={proof.rstrip()}\n```"


def sft_pairs(th, rng):
    """E0 recipe A on this theorem: every prover-verified lemma (attack, re-attack, GRPO rollouts), x2 if its pass rate <= 1/8, at most
    2 pairs if >= 1/2; half the prompts get 1-3 verified neighbouring lemmas as extra facts; plus verified practice variants."""
    RS = th.resolve(); allowed = set(RS); lib = tinfo(th.x)[0]
    open_bodies = {body(th.stmt(n)) for n in th.all_nodes() if n not in RS}; P = []
    nb_all = [m for m in th.all_nodes() if m in RS]
    for n in th.all_nodes():
        own = list(th.PP.get(n, []))
        if not own or body(th.stmt(n)) in open_bodies: continue
        recs = [y for y in th.REC.get(n, []) if y.get("n")]; tries = sum(y["n"] for y in recs); ok = sum(y["npass"] for y in recs)
        rate = ok / tries if tries else None; reps = 1
        if rate is not None and rate >= 0.5: own = own[:2]
        elif rate is not None and rate <= 1 / 8: reps = 2
        _, c = th.ctx(n, allowed)
        for _ in range(reps):
            for p in own:
                cc = c
                if rng.random() < 0.5:
                    nb = [m for m in nb_all if m != n and not F.uses(m, c)]
                    if nb: cc = c + "\n\n" + "\n\n".join(th.stmt(m) + " := by\n  sorry" for m in rng.sample(nb, min(len(nb), rng.randint(1, 3))))
                P.append(dict(prompt=T.step_prompt(lib, cc, n, th.stmt(n)), response=response(th.stmt(n), p), lemma=n))
    for v, y in th.tt.get("variants", {}).items():
        for p in y.get("proofs", [])[:2]: P.append(dict(prompt=T.step_prompt(lib, y["ctx"], v, y["stmt"]), response=response(y["stmt"], p), lemma=v))
    return P


def sft(th, R):
    """re-fit the theorem's adapter from public weights; load it into the home host's servers. -> B.ARMS keys or None."""
    P = sft_pairs(th, random.Random(1000 * th.tid + R))
    if not P: return None
    h = home(th.tid); rel = f"e2/{NAME}/{th.arm}"; tag = f"t{th.tid}_r{R}"
    data = "".join(json.dumps(p) + "\n" for p in P).encode()
    rc, o = remote(h, f"mkdir -p /scratch/bp/{rel}/data /scratch/bp/{rel}/ad && cat > /scratch/bp/{rel}/data/{tag}.jsonl", data, 120)
    g, lk = train_gpu(h)
    try:
        rc, o = remote(h, f"cd /scratch/bp && CUDA_VISIBLE_DEVICES={g} {PY} e0_sft.py {PROVER['model']} {rel}/data {rel}/ad --files {tag} > {rel}/ad/{tag}.log 2>&1; "
                          f"grep '\"tag\": \"{tag}\"' {rel}/ad/gpu_log.jsonl | tail -1", timeout=7200)
    finally: fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    try: info = json.loads(o.strip().splitlines()[-1])
    except (ValueError, IndexError): info = {}
    if info.get("tag") != tag: log(f"{th.arm} t{th.tid} r{R} SFT failed: {o[-300:]}"); return None
    gpu_add(th.arm, th.tid, "sft", info.get("gpu_secs", 0) + 60)          # + model load
    name = f"{NAME}_{th.arm}_S{th.tid}r{R}"; keys = load_adapter(h, name, f"/scratch/bp/{rel}/ad/{tag}")
    old = th.tt.get("adapters", {}).get("sft")
    if keys:
        th.tt.setdefault("adapters", {})["sft"] = dict(name=name, keys=keys, round=R, pairs=len(P), path=f"/scratch/bp/{rel}/ad/{tag}"); th.save()
        if old and old.get("name") and old["name"] != name: unload_adapter(h, old["name"])
    log(f"{th.arm} t{th.tid} r{R} SFT: {len(P)} pairs, {info.get('steps')} steps, {info.get('gpu_secs')} GPU-s, loaded on {len(keys)} servers")
    return keys


def grpo(th, R):
    """one GRPO round (E0 arm C) on the board; its verified rollouts on open lemmas are re-checked and recorded; adapter loaded."""
    if GPU[(th.arm, th.tid)] / 3600 >= GPU_CAP: log(f"{th.arm} t{th.tid} r{R} GRPO skipped: GPU cap {GPU_CAP} h used"); return None
    RS = th.resolve(); allowed = set(RS); lib = tinfo(th.x)[0]; L_ = []
    for n in th.all_nodes():
        if n in th.pend or n in th.tt.get("refuted", {}): continue
        if n not in RS: kind = "open"
        elif th.PP.get(n): kind = "train"
        else: continue
        _, c = th.ctx(n, allowed); L_.append(dict(name=n, stmt=th.stmt(n), ctx=c, prompt=T.step_prompt(lib, c, n, th.stmt(n)), kind=kind))
    if not any(l["kind"] == "open" for l in L_): return None
    h = home(th.tid); rel = f"e2/{NAME}/{th.arm}/rl"; tag = f"t{th.tid}_r{R}"
    rc, o = remote(h, f"mkdir -p /scratch/bp/{rel} && cat > /scratch/bp/{rel}/{tag}.json", json.dumps(dict(tid=th.tid, fold=R, lemmas=L_)).encode(), 120)
    hours = min(PROVER.get("grpo_hours", 0.5), GPU_CAP - GPU[(th.arm, th.tid)] / 3600)
    g, lk = train_gpu(h)
    try:
        rc, o = remote(h, f"cd /scratch/bp && rm -rf {rel}/{tag} && CUDA_VISIBLE_DEVICES={g} LEAN_THREADS=1 {PY} e0_rl.py {rel}/{tag}.json {rel}/{tag} --arm C "
                          f"--lr {PROVER.get('grpo_lr', 1e-4)} --gpu-hours {hours:.3f} --lean-par 2 --base /scratch/bp/{PROVER['model']} > {rel}/{tag}.log 2>&1; "
                          f"cat {rel}/{tag}/done.json; echo; echo @@ROLL; cat {rel}/{tag}/rollouts.jsonl 2>/dev/null; echo @@STEPS; cat {rel}/{tag}/steps.jsonl 2>/dev/null", timeout=4 * 3600)
    finally: fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    try: done = json.loads(o.split("@@ROLL")[0].strip().splitlines()[-1])
    except (ValueError, IndexError): log(f"{th.arm} t{th.tid} r{R} GRPO failed: {o[-300:]}"); return None
    gpu_add(th.arm, th.tid, "grpo", done.get("gpu_secs", 0))
    roll = [json.loads(l) for l in o.split("@@ROLL")[1].split("@@STEPS")[0].splitlines() if l.strip().startswith("{")]
    steps = [json.loads(l) for l in o.split("@@STEPS")[1].splitlines() if l.strip().startswith("{")]
    tries = collections.Counter()
    for st in steps:
        for gr in st.get("groups", []):
            for l in L_:
                if l["name"].endswith(gr["lemma"]): tries[l["name"]] += 16; break
    got = collections.defaultdict(list)
    for y in roll:
        if y["kind"] == "open" and y["proof"] not in got[y["lemma"]]: got[y["lemma"]].append(y["proof"])
    for n, ps in got.items():           # re-check on the Mac side with the strict batch checker before anything joins the board
        _, c = th.ctx(n, allowed); res = B.check(dict(name=n, stmt=th.stmt(n)), c, ps); good = [p.strip() for p, (ok, w) in zip(ps, res) if ok]
        rec = dict(arm=th.arm, round=R, tid=th.tid, item=n, alloc=0, n=tries.get(n, 16), npass=len(good), proofs=sorted(good, key=len)[:3], fails=[], phase="grpo")
        W(f"{th.A}/res.jsonl", rec)
        with lock:
            th.REC[n].append(rec)
            for p in good:
                if p not in th.PP[n]: th.PP[n].append(p)
    name = f"{NAME}_{th.arm}_G{th.tid}r{R}"; keys = load_adapter(h, name, f"/scratch/bp/{rel}/{tag}/final")
    old = th.tt.get("adapters", {}).get("grpo")
    if keys:
        th.tt.setdefault("adapters", {})["grpo"] = dict(name=name, keys=keys, round=R, path=f"/scratch/bp/{rel}/{tag}/final"); th.save()
        if old and old["name"] != name: unload_adapter(h, old["name"])
    log(f"{th.arm} t{th.tid} r{R} GRPO: {done.get('steps')} steps, {done.get('gpu_secs')} GPU-s, open lemmas verified in rollouts: {sorted(n[-30:] for n in got)}")
    return keys


# ---------------------------------------------------------------- attack: the mixture base : self-distilled : GRPO (1:1:1 per chunk)
_start = [0]


def families(th):
    ad = (th.tt or {}).get("adapters", {})
    return [("base", BASEFAM)] + [(k, ad[k]["keys"]) for k in ("sft", "grpo", "pkpo") if ad.get(k, {}).get("keys")]


WIDE = "--narrow" not in sys.argv     # 1 Jan 2027: the prover's prompt is no longer cut to its last 8,000 characters (ledger #46)
_tok_cache = {}


def ntok(prompt):
    """prompt tokens as the serving vLLM counts them (chat template included)."""
    h, lst = next(iter(PROVER["serve"].items())); port = lst[0][1]
    body = json.dumps(dict(model=PROVER.get("served", "e2base"), messages=[{"role": "user", "content": prompt}])).encode()
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"http://localhost:{port}/tokenize", body, {"Content-Type": "application/json"}), timeout=60))["count"]
        except Exception: time.sleep(10)
    return len(prompt) // 2                                   # conservative fallback (about 3 characters per token in practice)


def pprompt(lib, ctx, name, stmt):
    """the prover's prompt: with WIDE, the full lemma list and the statement always, and as much of the context (file prefix + earlier
    pieces) as the server's window leaves (max_model_len - max_tokens - 64 tokens), cut from the front; otherwise bpteach's last 8,000 chars."""
    if not WIDE: return T.step_prompt(lib, ctx, name, stmt)
    key = hash((lib, ctx, name, stmt))
    if key in _tok_cache: return _tok_cache[key]
    tail = "\n\n" + stmt + " := by\n  sorry"; mk = lambda c, l=lib: B.NOCOT.format(name=name, code=l + c + tail)
    limit = PROVER.get("max_model_len", 16384) - PROVER.get("max_tokens", 6000) - 64
    if ntok(mk(ctx)) <= limit: out = mk(ctx)
    else:
        lo, hi = 0, len(ctx)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if ntok(mk(ctx[-mid:])) <= limit: lo = mid
            else: hi = mid - 1
        out = mk(ctx[-lo:] if lo else "")
        if lo == 0 and ntok(out) > limit:                     # the list alone is too long: cut the list from the front (never the statement)
            l2 = lib
            while l2 and ntok(mk("", l2)) > limit: l2 = l2[len(l2) // 8:]
            out = mk("", l2)
    _tok_cache[key] = out; return out


def attack_one(th, R, name, stmt, ctx, nsamp, halt=None, phase="attack"):
    """sample the mixture in 16-sample chunks until a proof is verified or nsamp samples are used (fps.py's practice_piece)."""
    lib = tinfo(th.x)[0]; prompt = pprompt(lib, ctx, name, stmt); fams = families(th); t0 = time.time()
    with lock: k = _start[0]; _start[0] += 1
    seen, good, fails, used, gen, checks, extra = set(), [], [], 0, 0, 0, 0; by = collections.Counter(); byok = collections.Counter()
    while used < nsamp and not good and not (halt and halt.is_set()):
        nch = min(2, -(-(nsamp - used) // CH)); pick = [fams[(k + j) % len(fams)] for j in range(nch)]; k += nch
        def go(fk):
            fam, keys = fk; sv = random.choice(keys); B._puse.last = None; o = B.prover(sv, prompt, CH); return fam, o, (B._puse.last or {}).get("gen", 0)
        with cf.ThreadPoolExecutor(2) as ex: outs = list(ex.map(go, pick))
        cands = []
        for fam, os_, g_ in outs:
            gen += g_; used += len(os_)
            for o in os_:
                p = B.extract(o, name) if o.strip() else None
                if p is None: continue
                by[fam] += 1
                if p.strip() in seen: continue
                seen.add(p.strip()); cands.append((fam, p))
        if not cands: continue
        groups = [list(range(len(cands)))[i:i + F.BATCH] for i in range(0, len(cands), F.BATCH)]
        res = [None] * len(cands)
        with cf.ThreadPoolExecutor(len(groups)) as ex:
            for g, rr in ex.map(lambda g: (g, B.check(dict(name=name, stmt=stmt), ctx, [cands[i][1] for i in g])), groups):
                for i, r_ in zip(g, rr): res[i] = r_
        checks += len(cands)
        if any(w.startswith("INFRA") for _, w in res): return dict(infra=True, why=next(w for _, w in res if w.startswith("INFRA"))[:200])
        for (fam, p), (ok, w) in zip(cands, res):
            if ok: good.append(p.strip()); byok[fam] += 1
            elif w == "not confirmed (enough passes)": extra += 1; byok[fam] += 1
            elif w: fails.append((p, w[:600]))
    gpu_add(th.arm, th.tid, "sample", gen / GEN_RATE)
    good = sorted(set(good), key=len)
    return dict(n=used, npass=len(good) + extra, proofs=good[:3], fails=sorted(fails, key=lambda f: (f[1].count("error"), -len(f[0])))[:2],
                by=dict(by), byok=dict(byok), gen_tokens=gen, checks=checks, secs=round(time.time() - t0), phase=phase)


def open_items(th, R, cap):
    return [(n, k) for n, k in F.open_items(th, R, cap) if n not in th.tt.get("refuted", {})]


def attack_round(th, R, phase):
    arm, tid = th.arm, th.tid; done = {y["item"] for y in jl(f"{th.A}/res.jsonl") if y["tid"] == tid and y["round"] == R and y.get("phase") == phase}
    RS = th.resolve(); allowed = set(RS); jobs = [j for j in open_items(th, R, F.MAXIT["L"]) if j[0] not in done]
    halt = threading.Event(); pre = THM in RS
    def one(job):
        n, ns = job
        if halt.is_set(): return
        try: r = attack_one(th, R, n, th.stmt(n), th.ctx(n, allowed)[1], ns, halt, phase)
        except Exception as e: r = dict(n=0, npass=0, proofs=[], fails=[], infra=True, why=f"{type(e).__name__}: {e}"[:200])
        rec = dict(arm=arm, round=R, tid=tid, item=n, alloc=ns, **r); rec.setdefault("phase", phase)
        W(f"{th.A}/infra.jsonl" if rec.get("infra") else f"{th.A}/res.jsonl", rec)
        if not rec.get("infra"):
            with lock:
                th.REC[n].append(rec)
                for p in rec["proofs"]:
                    if p not in th.PP[n]: th.PP[n].append(p)
                if rec["proofs"] and not pre and THM in th.resolve(): halt.set()
        log(f"{arm} t{tid} r{R} {phase} {n[-40:]}: {rec['npass']}/{rec['n']}" + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""))
    t0 = time.time()
    with cf.ThreadPoolExecutor(max(1, min(len(jobs), 8))) as ex: list(ex.map(one, jobs))
    W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase=phase, items=len(jobs), secs=round(time.time() - t0)))


# ---------------------------------------------------------------- disproof: the negation of each open lemma, 32 base samples
def negation(stmt, name):
    """`lemma n BINDERS : P` -> (`theorem n_neg : ¬ (∀ BINDERS, P)`, name); None if the statement cannot be split."""
    s = B.S.strip_comments(stmt); m = re.search(r"(?:theorem|lemma)\s+" + re.escape(name) + r"(?![\w'.])", s)
    if not m: return None
    rest = s[m.end():]; depth = 0
    for i, ch in enumerate(rest):
        if ch in "([{⦃⟨": depth += 1
        elif ch in ")]}⦄⟩": depth -= 1
        elif ch == ":" and depth == 0 and rest[i:i + 2] != ":=":
            binders, prop = rest[:i].strip(), rest[i + 1:].strip()
            nn = f"{T.short(name)}_neg"
            return (f"theorem {nn} : ¬ ({('∀ ' + binders + ', ') if binders else ''}{prop})", nn)
    return None


def disprove_round(th, R):
    RS = th.resolve(); allowed = set(RS); ref = th.tt.setdefault("refuted", {}); done = set(th.tt.setdefault("disproof_tried", {}).get(str(R), []))
    nobad = th.tt.setdefault("neg_bad", [])
    todo = [n for n in th.all_nodes() if n not in RS and n not in th.pend and n not in ref and n not in done and n not in nobad]
    def one(n):
        ng = negation(th.stmt(n), n)
        if not ng: return n, "bad"
        st, nn = ng; _, c = th.ctx(n, allowed)
        rc, o = B.lean(c + "\n\n" + st + " := by\n  sorry\n")
        if o.startswith("error:"): return n, None                                     # infra: try again next round
        if T.errors_after(o, (c + "\n\n").count("\n") + 1): return n, "bad"          # the negation does not elaborate: skip
        outs = B.prover(BASEFAM[hash(n) % len(BASEFAM)], pprompt(tinfo(th.x)[0], c, nn, st), 32)
        gen = (B._puse.last or {}).get("gen", 0); gpu_add(th.arm, th.tid, "sample", gen / GEN_RATE)
        cands = sorted({p.strip() for p in (B.extract(o_, nn) for o_ in outs if o_.strip()) if p})
        if not cands: return n, None
        res = B.check(dict(name=nn, stmt=st), c, cands)
        ok = [p for p, (g, _) in zip(cands, res) if g]
        return n, (dict(stmt=st, proof=min(ok, key=len), round=R) if ok else None)
    with cf.ThreadPoolExecutor(max(1, min(len(todo), 8))) as ex:
        for n, r in ex.map(one, todo):
            if r == "bad": nobad.append(n)
            elif r: ref[n] = r; log(f"{th.arm} t{th.tid} r{R} REFUTED {n[-40:]}")
    th.tt["disproof_tried"][str(R)] = todo; th.save()
    W(f"{th.A}/phases.jsonl", dict(tid=th.tid, round=R, phase="disprove", items=len(todo), refuted=sum(1 for n in todo if n in ref)))


# ---------------------------------------------------------------- look again: coach moves + FINISH + PRACTICE, verified proofs shown
LOOK = """

Two more moves are available in this round (this is a LOOK-AGAIN call: the board below shows every PROVED piece WITH its proof):
FINISH (optional, at most one): if the PROVED pieces already give a proof of the theorem, write the theorem `{thm}` with its statement unchanged and a complete proof that uses PROVED pieces by name and Mathlib. Output a line `### FINISH` followed by exactly one ```lean4 code block.
PRACTICE (optional, for at most 2 work items): up to 4 EASIER VARIANTS or special cases of a stuck item, named `<item>_v{R}_1`, `<item>_v{R}_2`, ... each followed by `:= by sorry`. The prover attacks them; the ones it proves become its training data, so it learns the idioms the item needs. Each variant must be true and clearly easier than the item. Output a line `### PRACTICE <item>` followed by exactly one ```lean4 code block.
Pieces marked REFUTED are false as stated (the prover proved their negation): route around them."""


def plan_code(th, RS):
    lib, tp, t, r = tinfo(th.x); tt = th.tt; ref = tt.get("refuted", {}); s = []
    def line(m):
        if m in RS: return f"{th.stmt(m)} :={RS[m][1].rstrip()[:700]}  -- PROVED"
        if m in ref: return f"{th.stmt(m)} := by sorry  -- REFUTED: the prover proved `{ref[m]['stmt'][:300]}`"
        lab = "NOT PROVED (proof from its lemmas checked)" if tt["asm"].get(m) and any(a["deps"] for a in tt["asm"][m]) else "NOT PROVED"
        return f"{th.stmt(m)} := by sorry  -- {lab}"
    for p in th.ranked_plans(RS):
        s.append(f"-- ===== {'ROUTE' if p['kind'] == 'route' else 'PLAN'} {p['id']} ({sum(x_ in RS for x_ in p['steps'])}/{len(p['steps'])} steps proved)")
        for st_name in p["steps"]:
            for m in tt["order"].get(st_name, []): s.append(line(m))
            s.append(line(st_name))
        s.append(f"-- the theorem via {p['id']}:\n{t['stmt']} :={p['asm'].rstrip()[:1200]}")
    if "--narrow" in sys.argv: return lib[-3000:] + tp[-8000:] + "\n\n" + "\n\n".join(s)
    return lib + tp + "\n\n" + "\n\n".join(s)          # 1 Jan 2027: full lists and file prefix (ledger #46)


def check_variants(th, n, block, R):
    lem, _ = F.parse_block(block, "@none@", f"{T.short(n)}_v{R}_")
    lem = [l for l in lem if l["name"] not in th.tt["nodes"] and l["name"] not in th.tt["variants"]][:4]
    if not lem: return [], "no variants named " + f"{T.short(n)}_v{R}_k"
    _, c = th.ctx(n); head = c + "\n\n"; src = head; ranges = []; line = head.count("\n") + 1
    for l in lem:
        blk = l["stmt"] + " := by\n  sorry\n\n"; ranges.append((l, line, line + blk.count("\n") - 1)); src += blk; line += blk.count("\n")
    rc, o = B.lean(src)
    if o == "error: timeout" or o.startswith("error: ssh"): return [], "INFRA"
    errs = T.errors_after(o, head.count("\n") + 1)
    ok = [l for l, a, b in ranges if not any(a <= e <= b for e, _ in errs)]
    for l in ok: th.tt["variants"][l["name"]] = dict(stmt=l["stmt"], parent=n, round=R, ctx=c, proofs=[])
    th.save(); return ok, ("" if ok else "; ".join(e.split(": error", 1)[-1][:200] for _, e in errs[:3]))


def last_verdicts(th, R):
    """what failed (or worked) from the previous look: moves that did not compile, route lemmas, practice variants."""
    prev = [y for y in jl(f"{th.A}/coach.jsonl") if y["tid"] == th.tid and y["round"] == R - 1]
    out = []; RS = th.resolve()
    if prev:
        y = prev[-1]
        for k in ("finish", "route"):
            v = y.get(k) or {}
            if v.get("kind") == "failed": out.append(f"- your {k.upper()} did not compile: {v['err'][:500]}")
            elif v.get("id"):
                p = th.P(v["id"]); op = [m for m in p["deps"] if m not in RS]
                out.append(f"- your {k.upper()} ({v['id']}) compiled; " + (f"still missing: {', '.join('`' + m + '`' for m in op)}" if op else "all its pieces are proved"))
        for n, v in y.get("results", {}).items():
            if v.get("kind") == "failed": out.append(f"- your move on `{n}` did not compile: {v['err'][:400]}")
    for v, yy in th.tt.get("variants", {}).items():
        if yy["round"] == R - 1 and yy.get("tried"):
            out.append(f"- practice variant `{v}`: " + ("PROVED by the prover" if yy.get("proofs") else f"not proved in {yy.get('n', 0)} attempts" +
                       (f"; a failed attempt's Lean error: {yy['fail'][:300]}" if yy.get("fail") else "")))
    return out


def look_again(th, R):
    arm, tid, x = th.arm, th.tid, th.x; thm = T.short(tinfo(x)[2]["name"])
    RS = th.resolve(); items_ = work_items(th, RS, F.MAXW) if "--narrow" not in sys.argv else th.blocking(RS, F.MAXW)
    head = brief(F.COACH, x).replace("{n}", str(N)).replace("{R}", str(R)).replace("{thm}", thm) + LOOK.replace("{thm}", thm).replace("{R}", str(R))
    prompt = head + "\n\n```lean4\n" + plan_code(th, RS) + "\n```\n\nWORK ITEMS:\n" + ("\n\n".join(f"{k + 1}. `{n}`\n" + F.report_item(th, n, RS) for k, n in enumerate(items_)) or "(none)")
    fb = last_verdicts(th, R)
    if fb: prompt += "\n\nLEAN'S VERDICTS ON YOUR LAST ANSWER (round " + str(R - 1) + "):\n" + "\n".join(fb)
    os.makedirs(f"{th.A}/prompts", exist_ok=True); open(f"{th.A}/prompts/c{R}_{tid}.txt", "w").write(prompt)
    rec = dict(tid=tid, round=R, items=items_, results={}, prompt_chars=len(prompt)); todo = list(items_) + ["@ROUTE", "@FINISH"]; hist = ""; answers = []; newv = []
    for call in range(2):
        try: o = F.ocall(arm, tid, "coach", prompt + hist)
        except BudgetStop as e: rec["budget"] = str(e); break
        answers.append(o); secs = {}; prac = {}
        for m in re.finditer(r"###\s*(?:ITEM\s+(\S+)|(ROUTE)|(FINISH)|PRACTICE\s+(\S+))[^\n]*\n(.*?)(?=###\s*(?:ITEM|ROUTE|FINISH|PRACTICE)|\Z)", o, re.S):
            if m.group(4): prac[m.group(4).strip("` ")] = m.group(5)
            else: secs["@ROUTE" if m.group(2) else "@FINISH" if m.group(3) else m.group(1).strip("` ")] = m.group(5)
        errs = {}
        for n in todo:
            sec = secs.get(n) if n.startswith("@") else next((v for k_, v in secs.items() if not k_.startswith("@") and T.short(k_) == T.short(n)), None)
            if n.startswith("@") and sec is None: continue
            if not n.startswith("@") and sec is not None and sec.strip().upper().startswith("SKIP"): rec["results"][n] = dict(kind="skip"); continue
            cbs = re.findall(r"```lean4?\n(.*?)```", sec or "", re.S)
            if not cbs: errs[n] = "no ```lean4 block under `### " + {"@ROUTE": "ROUTE", "@FINISH": "FINISH"}.get(n, "ITEM " + n) + "`"; continue
            if n in ("@ROUTE", "@FINISH"):
                rt, err = F.check_route(th, cbs[-1], R)
                if err.startswith("INFRA"): rec["infra"] = True; break
                if err: errs[n] = err; continue
                if n == "@FINISH" and rt["lem"]: errs[n] = "FINISH may not introduce new lemmas (use ROUTE)"; continue
                pid = ("r" if n == "@ROUTE" else "f") + str(R)
                while any(p["id"] == pid for p in th.plans()): pid += "b"
                th.add_plan(pid, "route" if n == "@ROUTE" else "finish", [(l["name"], l["stmt"]) for l in rt["lem"]], rt["proof"], R, deps=rt["deps"]); th.save()
                rec["route" if n == "@ROUTE" else "finish"] = dict(id=pid, n_lemmas=len(rt["lem"]), deps=rt["deps"], open_deps=[d for d in rt["deps"] if d not in RS]); continue
            kind, proof, lem, deps, err = F.check_item(th, n, cbs[-1], f"{T.short(n)}_r{R}_")
            if err.startswith("INFRA"): rec["infra"] = True; break
            if err: errs[n] = err; continue
            nd = th.tt["nodes"][n]; g = nd["step"]; lst = th.tt["order"].setdefault(g, [])
            for l in lem:
                th.tt["nodes"][l["name"]] = dict(stmt=l["stmt"], plan=nd["plan"], step=g, parent=n, round=R, depth=nd["depth"] + 1)
                lst.insert(len(lst) if n == g else lst.index(n), l["name"])
            th.tt["asm"].setdefault(n, []).append(dict(round=R, proof=proof, deps=deps, kind=kind))
            th.P(nd["plan"])["last_move"] = R; th.save(); rec["results"][n] = dict(kind=kind, n_lemmas=len(lem), deps=deps)
        for n, blk in list(prac.items())[:2]:
            tgt = next((m for m in th.all_nodes() if T.short(m) == T.short(n)), None); cb = re.findall(r"```lean4?\n(.*?)```", blk, re.S)
            if tgt and cb and not any(v["parent"] == tgt and v["round"] == R for v in th.tt["variants"].values()):
                ok, err = check_variants(th, tgt, cb[-1], R); newv += [l["name"] for l in ok]
                rec.setdefault("practice", {})[tgt] = dict(ok=[l["name"] for l in ok], err=err[:300])
        if rec.get("infra") or not errs or call == 1:
            for n, e in errs.items():
                if n.startswith("@"): rec[n[1:].lower()] = dict(kind="failed", err=e[:400])
                else: rec["results"][n] = dict(kind="failed", err=e[:400])
            break
        todo = list(errs)
        hist = "\n\nYour answer:\n" + o[-6000:] + "\n\nThese did not compile:\n" + "\n".join(f"- `{n.strip('@') if n.startswith('@') else n}`: {e[:500]}" for n, e in errs.items()) + \
               "\nFix them. Output only these, same format (`### ITEM <name>`, `### ROUTE` or `### FINISH`, then one ```lean4 block each)."
    os.makedirs(f"{th.A}/answers", exist_ok=True); open(f"{th.A}/answers/c{R}_{tid}.txt", "a").write("\n\n======== REPAIR CALL ========\n\n".join(answers))
    rec["variants"] = newv; W(f"{th.A}/coach.jsonl", rec)
    log(f"{arm} t{tid} look-again r{R}: " + ", ".join(f"{n[-28:]}={v['kind']}" for n, v in rec["results"].items()) +
        "".join(f", {k.upper()}={'ok' if 'id' in rec[k] else 'failed'}" for k in ("route", "finish") if k in rec) +
        (f", {len(newv)} variants" if newv else "") + f" [${F.SPENT[(arm, tid)]['cost']:.2f}]")
    if rec.get("budget"): raise BudgetStop(rec["budget"])
    return rec


def attack_variants(th, R):
    todo = [(v, y) for v, y in th.tt.get("variants", {}).items() if y["round"] == R and not y.get("tried")]
    def one(vy):
        v, y = vy; r = attack_one(th, R, v, y["stmt"], y["ctx"], N, phase="variant"); y["tried"] = True
        if not r.get("infra"): y["proofs"] = r["proofs"]; y["npass"] = r["npass"]; y["n"] = r["n"]; y["fail"] = (r.get("fails") or [["", ""]])[0][1]
        log(f"{th.arm} t{th.tid} r{R} variant {v[-40:]}: {r.get('npass')}/{r.get('n')}")
    with cf.ThreadPoolExecutor(max(1, min(len(todo), 8))) as ex: list(ex.map(one, todo))
    th.save()


# ---------------------------------------------------------------- solves and path labels
def solve_check(th, R, phase):
    for k in range(3):
        y = th.try_solve()
        if not y.get("infra"): break
        time.sleep(120)
    if not y["solved"]: return False
    why = th.audit(y); s = F.SPENT[(th.arm, th.tid)]; p = th.P(y["via"])
    # path labels (paper Sec. 2): (a) the prover closed the last lemma of a plan; (b) the frontier model proved T from verified lemmas
    # (FINISH, or a route with no new lemma); (c) a look-again route whose new lemmas the prover then proved; (d) the frontier model
    # proved a missing lemma (a coach PROVE/SPLIT move completed the plan); (e) the prover proved T directly (P arm only)
    if p["kind"] == "finish" or (p["kind"] == "route" and not p["steps"]): label = "b"
    elif phase == "look": label = "c" if p["kind"] == "route" else "d"
    elif p["kind"] == "route" and (p["id"].startswith("r") or p["id"] == "e1"): label = "c"
    else: label = "a"
    rec = dict(arm=th.arm, tid=th.tid, round=R, phase=phase, via=y["via"], via_kind=p["kind"], path=label, sources=y["sources"], audit_ok=not why,
               audit_why=why, solve_usd=round(s["cost"], 3), solve_tot=s["tot"], within_cap=s["cost"] <= BUDGET_USD, gpu_h=round(GPU[(th.arm, th.tid)] / 3600, 3), src=y["src"])
    W(f"{th.A}/solved.jsonl", rec)
    log(f"{th.arm} t{th.tid} SOLVED r{R} ({phase}) via {y['via']} path ({label}) ${s['cost']:.2f}, audit {'ok' if not why else 'FAIL ' + '; '.join(why)[:200]}")
    return not why


def run_L(x, from_dir=None, e0_files=()):
    arm = "L"; th = F.Theorem(arm, x); tid = x["tid"]
    if any(y["tid"] == tid and y.get("audit_ok") for y in jl(f"{th.A}/solved.jsonl")): return
    if any(y["tid"] == tid and y.get("final") for y in jl(f"{th.A}/status.jsonl")): return
    status = dict(arm=arm, tid=tid, final=True, solved=False, stop="rounds")
    ph = lambda: {(y["round"], y["phase"]) for y in jl(f"{th.A}/phases.jsonl") if y["tid"] == tid}
    def step(R, phase, fn, check=True):
        if (R, phase + "@done") in ph(): return False
        fn(); W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase=phase + "@done"))
        return check and solve_check(th, R, phase)
    try:
        if from_dir: from_board(th, from_dir, e0_files)
        else: init_plans(th)
        th.tt.setdefault("refuted", {}); th.tt.setdefault("variants", {})
        load_fams(th)                                               # resume: the servers may have restarted; load the adapters again
        if solve_check(th, 0, "start"): raise StopIteration
        if step(0, "attack", lambda: attack_round(th, 0, "attack")): raise StopIteration
        for R in range(1, ROUNDS + 1):
            def train():
                with cf.ThreadPoolExecutor(2) as ex:
                    fs = [ex.submit(sft, th, R), ex.submit(grpo, th, R)]; [f.result() for f in fs]
            if step(R, "train", train): raise StopIteration
            if step(R, "reattack", lambda: attack_round(th, R, "reattack")): raise StopIteration
            step(R, "disprove", lambda: disprove_round(th, R), check=False)
            if step(R, "look", lambda: look_again(th, R)): raise StopIteration
            step(R, "variants", lambda: attack_variants(th, R), check=False)
            if step(R, "attack", lambda: attack_round(th, R, "attack")): raise StopIteration
    except StopIteration: status.update(solved=True, stop="solved")
    except BudgetStop as e:
        status.update(stop="budget", why=str(e)[:200])
        if solve_check(th, -1, "final"): status.update(solved=True, stop="solved")
    status.update(spent=dict(F.SPENT[(arm, tid)]), gpu_h=round(GPU[(arm, tid)] / 3600, 3)); W(f"{th.A}/status.jsonl", status)
    log(f"=== {arm} t{tid} {x['name'][:40]}: {status['stop']} solved={status['solved']} ${status['spent']['cost']:.2f} GPU {status['gpu_h']} h")


# ---------------------------------------------------------------- trip: the round trip on E0's trained boards
E1RES = os.path.join(B.ROOT, "runs/bp/rt/E1/res.jsonl")
R0 = 20     # trip rounds are numbered R0+1, R0+2, ... so new names (`_r21_k`, `_route21_k`, `_v21_k`) never meet the loop's (rounds <= 10)
SECT = r"(?=###\s*(?:PROOF|ROUTE|LEMMA)|\Z)"


WAIT_E1 = set(B.arg("--wait-e1", "").split(","))
def carry_rows(tid): return [y for y in jl(E1RES) if y["tid"] == tid and y["cond"] == "ii" and not y.get("capped") and not y.get("error")]


def carry_e1(th):
    """E1 (ii)'s look on this theorem, if it ran: Opus's proofs of open lemmas (re-checked here) and its last route that compiles
    (lemmas `{thm}_la_k` renamed `{thm}_route20_k`, plan id e1, round 20)."""
    rows = carry_rows(th.tid)
    if not rows: return dict(ran=False)
    y = rows[-1]; lib, tp, t, r = tinfo(th.x); thm = T.short(t["name"]); out = dict(ran=True, solved=y.get("solved"), path=y.get("path"), lemmas=[], route=None)
    want = set(y.get("lemmas_proved") or [])
    for ans in y.get("answers", []):
        for m in re.finditer(r"###\s*LEMMA\s+(\S+)[^\n]*\n(.*?)" + SECT, ans, re.S):
            n = next((k for k in th.all_nodes() if T.short(k) == T.short(m.group(1).strip("` "))), None)
            cb = re.findall(r"```lean4?\n(.*?)```", m.group(2), re.S)
            if n is None or n not in want or not cb or n in out["lemmas"]: continue
            kind, proof, lem, deps, err = F.check_item(th, n, cb[-1], "@none@")
            if not err: th.tt["asm"].setdefault(n, []).append(dict(round=R0, proof=proof, deps=deps, kind="prove", carried="e1")); out["lemmas"].append(n)
    for ans in reversed(y.get("answers", [])):
        m = re.search(r"###\s*ROUTE[^\n]*\n(.*?)" + SECT, ans, re.S); cb = re.findall(r"```lean4?\n(.*?)```", m.group(1), re.S) if m else []
        if not cb: continue
        rt, err = F.check_route(th, cb[-1].replace(f"{thm}_la_", f"{thm}_route{R0}_"), R0)
        if not err:
            th.add_plan("e1", "route", [(l["name"], l["stmt"]) for l in rt["lem"]], rt["proof"], R0, deps=rt["deps"])
            out["route"] = dict(n=len(rt["lem"]), deps=rt["deps"]); break
    th.tt["e1"] = out; th.save(); return out


def load_fams(th):
    """(re)load the theorem's adapters into its home servers: E0's (lists of parts) or the latest re-fit (one path)."""
    h = home(th.tid); ad = th.tt.setdefault("adapters", {})
    spec = PROVER.get("adapters", {}).get(str(th.tid), {})
    for fam in ("sft", "grpo", "pkpo"):
        if fam not in ad and spec.get(fam): ad[fam] = dict(parts=[[nm, f"/scratch/bp/{p_}"] for nm, p_ in spec[fam]], round=0)
    for fam, a in ad.items():
        if a.get("parts"): a["keys"] = [k for nm, p_ in a["parts"] for k in load_adapter(h, nm, p_)]
        elif a.get("path"): a["keys"] = load_adapter(h, a["name"], a["path"])
    th.save(); return {f: len(a.get("keys", [])) for f, a in ad.items()}


def verified_sig(th):
    return sorted(n for n in th.all_nodes() if th.PP.get(n)) + sorted(v for v, y in th.tt.get("variants", {}).items() if y.get("proofs"))


def attack_new(th, R):
    """attack every open piece no prover has tried (new lemmas from looks; carried route lemmas): N samples each, the mixture."""
    arm, tid = th.arm, th.tid; RS = th.resolve(); allowed = set(RS); pre = THM in RS
    e0n = set(th.tt.get("e0_nodes", [])); ref = th.tt.get("refuted", {})
    tried = {n for n, recs in th.REC.items() if any(y.get("round", -1) >= 0 and y.get("phase") == "attack" for y in recs)}
    jobs = [n for n in th.all_nodes() if n not in RS and n not in th.pend and n not in ref and n not in e0n and n not in tried]
    halt = threading.Event()
    def one(n):
        if halt.is_set(): return
        try: r = attack_one(th, R, n, th.stmt(n), th.ctx(n, allowed)[1], N, halt, "attack")
        except Exception as e: r = dict(n=0, npass=0, proofs=[], fails=[], infra=True, why=f"{type(e).__name__}: {e}"[:200])
        rec = dict(arm=arm, round=R, tid=tid, item=n, alloc=N, **r); rec.setdefault("phase", "attack")
        W(f"{th.A}/infra.jsonl" if rec.get("infra") else f"{th.A}/res.jsonl", rec)
        if not rec.get("infra"):
            with lock:
                th.REC[n].append(rec)
                for p in rec["proofs"]:
                    if p not in th.PP[n]: th.PP[n].append(p)
                if rec["proofs"] and not pre and THM in th.resolve(): halt.set()
        log(f"{arm} t{tid} r{R} attack {n[-40:]}: {rec['npass']}/{rec['n']} {rec.get('byok', {})}" + (" INFRA " + rec.get("why", "")[:80] if rec.get("infra") else ""))
    t0 = time.time()
    with cf.ThreadPoolExecutor(max(1, min(len(jobs), 8))) as ex: list(ex.map(one, jobs))
    W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase="attack", items=len(jobs), secs=round(time.time() - t0)))


def refit(th, R):
    sig = verified_sig(th)
    if sig == th.tt.get("fit_sig") and th.tt.get("adapters", {}).get("sft", {}).get("keys"): return
    if sft(th, R): th.tt["fit_sig"] = sig; th.save()


def run_trip(x, from_dir, e0_files):
    arm = "T"; th = F.Theorem(arm, x); tid = x["tid"]
    if any(y["tid"] == tid and y.get("audit_ok") for y in jl(f"{th.A}/solved.jsonl")): return
    if any(y["tid"] == tid and y.get("final") for y in jl(f"{th.A}/status.jsonl")): return
    status = dict(arm=arm, tid=tid, final=True, solved=False, stop="rounds")
    ph = lambda: {(y["round"], y["phase"]) for y in jl(f"{th.A}/phases.jsonl") if y["tid"] == tid}
    def step(R, phase, fn, check=True):
        if (R, phase + "@done") in ph(): return False
        fn(); W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase=phase + "@done"))
        return check and solve_check(th, R, phase)
    while th.tt is None and str(tid) in WAIT_E1 and not carry_rows(tid) and subprocess.run(["pgrep", "-f", "e1.py run"], capture_output=True).returncode == 0:
        time.sleep(60)                                             # E1 (ii) is still running on this theorem: start from its look
    try:
        if th.tt is None:
            from_board(th, from_dir, e0_files); th.tt["e0_nodes"] = list(th.tt["nodes"]); th.save()
            e1 = carry_e1(th); th.__init__(arm, x)
            th.tt["fit_sig"] = verified_sig(th); th.save()
            RS = th.resolve()
            W(f"{th.A}/start.jsonl", dict(tid=tid, nodes=len(th.all_nodes()), proved=sum(1 for n in th.all_nodes() if n in RS), plans=len(th.plans()),
                                          e0_proofs=sum(1 for ys in th.REC.values() for y in ys if y.get("carried") == "e0"), e1=e1))
            log(f"{arm} t{tid} start: {len(th.all_nodes())} pieces, {sum(1 for n in th.all_nodes() if n in RS)} proved, E1 (ii): {e1}")
        fams = load_fams(th); log(f"{arm} t{tid} adapters loaded: {fams}")
        if not th.tt["adapters"].get("sft", {}).get("keys"): step(R0, "fit0", lambda: sft(th, R0), check=False)   # no E0 adapter A (sweep theorems)
        if solve_check(th, R0, "start"): raise StopIteration
        if step(R0, "attack", lambda: attack_new(th, R0)): raise StopIteration
        for R in range(R0 + 1, R0 + ROUNDS + 1):
            step(R, "disprove", lambda: disprove_round(th, R), check=False)
            if step(R, "look", lambda: look_again(th, R)): raise StopIteration
            step(R, "variants", lambda: attack_variants(th, R), check=False)
            if step(R, "attack", lambda: attack_new(th, R)): raise StopIteration
            step(R, "refit", lambda: refit(th, R), check=False)
    except StopIteration: status.update(solved=True, stop="solved")
    except BudgetStop as e:
        status.update(stop="budget", why=str(e)[:200])
        if solve_check(th, -1, "final"): status.update(solved=True, stop="solved")
    status.update(spent=dict(F.SPENT[(arm, tid)]), gpu_h=round(GPU[(arm, tid)] / 3600, 3)); W(f"{th.A}/status.jsonl", status)
    log(f"=== {arm} t{tid} {x['name'][:40]}: {status['stop']} solved={status['solved']} ${status['spent']['cost']:.2f} GPU {status['gpu_h']} h")


# ---------------------------------------------------------------- route closures and work items (1 Jan 2027)
def leaves(th, RS, p):
    """the open leaves of plan p's full closure: every unproved piece its assembly needs (p['deps'], including other plans' lemmas),
    followed down through checked proofs-from-lemmas to the deepest unproved pieces."""
    out = []; memo = {}
    def deepest(n, seen):
        if n in seen or n in RS: return []
        if n in memo: return memo[n]
        memo[n] = deepest_(n, seen | {n}); return memo[n]
    def deepest_(n, seen):
        alts = ([th.pend[n]] if n in th.pend else []) + [[d for d in a["deps"] if d not in RS] for a in th.tt["asm"].get(n, [])]
        if not alts: return [n]
        best = None
        for unres in alts:                                   # a piece proved from lemmas: follow the alternative with the fewest open leaves
            L = [] if not unres else list(dict.fromkeys(m for d in unres for m in deepest(d, seen)))
            if best is None or len(L) < len(best): best = L
        return best or [n]
    for s_ in p["deps"]:
        for m in deepest(s_, set()):
            if m not in out: out.append(m)
    return out


def nearest_routes(th, RS, k=3):
    """plans and routes ranked by fewest open leaves over the full closure (ties: more steps proved, then older)."""
    rk = sorted(((len(leaves(th, RS, p)), -th.progress(p, RS), p["round"], i, p) for i, p in enumerate(th.plans())), key=lambda z: z[:4])
    return [(p["id"], leaves(th, RS, p)) for *_, p in rk[:k]]


def work_items(th, RS, cap):
    """the look's work items: the nearest route's open leaves first (all of them, even beyond cap), then round-robin as before."""
    if THM in RS: return []
    near = nearest_routes(th, RS, 1); first = [n for n in (near[0][1] if near else []) if n not in th.tt.get("refuted", {})]
    rest = [n for n in th.blocking(RS, cap + len(first)) if n not in first]
    return first + rest[:max(0, cap - len(first))]


# ---------------------------------------------------------------- fin: "finish from the trained lemmas" (approved 1 Jan 2027)
FIN_FROM = os.path.join(B.ROOT, "runs/bp/e2/trip/T")
RF = 40      # fin rounds: 41 = first pass, 42 = split, 43 = second pass (names `_r42_k` never meet the trip's rounds 21-32)
DIRECT = """You are proving one lemma of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. The lemma is an open piece of a plan for the theorem `{thm}`. Below: the lists of statements from the development (available by name), the file up to the theorem, and the whole board of plans (every piece marked PROVED with its proof, or NOT PROVED).

Prove the NOT PROVED lemma `{n}`. In its proof you may use Mathlib, the file's earlier statements, the listed statements, and ONLY these board pieces (they come right before the lemma in the checked file): {avail}. Other board pieces are NOT available when your proof is checked.

Output a line `### ITEM {n}` followed by exactly one ```lean4 code block containing the lemma with its statement unchanged and a complete proof. No `sorry`, `admit`, `native_decide` or new axioms."""
SPLIT1 = """

This lemma has resisted both the prover (256 samples) and two direct proofs. SPLIT it: write at most 4 NEW smaller lemmas named `{n}_r{R}_1`, `{n}_r{R}_2`, ..., each followed by `:= by sorry`, then `{n}` with its statement unchanged and a complete proof that uses them (and the available pieces). Each new lemma must be TRUE, stated with every hypothesis it needs, and clearly easier than `{n}`; aim for lemmas a 7B prover can do in a few lines. Output `### ITEM {n}` followed by exactly one ```lean4 code block with the new lemmas and `{n}`."""
FINISH1 = """

Every piece of plan `{pid}` is now PROVED, but its assembly does not compile: {err}
Write the theorem `{thm}` with its statement unchanged and a complete proof that uses PROVED pieces by name and Mathlib. Output a line `### FINISH` followed by exactly one ```lean4 code block."""


def avail(th, n):
    """names of the board pieces the checker puts before n (fps.Theorem.ctx)."""
    nd = th.tt["nodes"][n]; p = th.P(nd["plan"]); g = nd["step"]; lst = th.tt["order"].get(g, [])
    pre = lst if n == g else lst[:lst.index(n)]; facts = p["steps"][:p["steps"].index(g)]
    if p["kind"] == "route": facts = [m for q in th.plans() if q["id"] != p["id"] for m in q["steps"]] + facts
    return facts + pre


def who(th, n):
    """which node supplied the proof the board uses for n."""
    RS = th.resolve()
    if n not in RS: return "open"
    src, pf, _ = RS[n]
    if src != "prover":
        a = next((a for a in th.tt["asm"].get(n, []) if a["proof"] == pf), {})
        w = "frontier proof" if a.get("kind") == "prove" else "frontier split, assembled from sub-lemmas" if a.get("kind") == "split" else "assembled"
        return w + (" (fin)" if a.get("by") == "fin_opus" else f" (round {a.get('round')})")
    for y in th.REC.get(n, []):
        if pf in (y.get("proofs") or []):
            if y.get("carried") == "e0": return "trained E0 prover"
            if y.get("carried") == "trip": return "trip prover (mixture)"
            if y.get("carried"): return "loop prover"
            return "fin prover " + ",".join(f"{k}:{v}" for k, v in (y.get("byok") or {}).items())
    return "prover"


def fin_init(th):
    if th.tt is not None: return
    tr = json.load(open(f"{FIN_FROM}/trees/{th.tid}.json")); th.tt = tr; th.tt["fin_from"] = FIN_FROM; th.save()
    for y in jl(f"{FIN_FROM}/res.jsonl"):
        if y["tid"] == th.tid: W(f"{th.A}/res.jsonl", dict(y, arm=th.arm, carried=y.get("carried") or "trip"))
    th.__init__(th.arm, th.x)


FIN_INFL = collections.Counter(); FIN_MEAN = [0.3, 1]      # in-flight frontier calls per theorem; running mean $ per call
FIN_CAP = {17: 5.3376 + 3, 2: 4.7328 + 3, 4: 5.0876 + 3}    # 1 Jan ~19:10: $5 per theorem with prompt (B); these 3 had spent their $4 on pass 1
def fin_cap(tid): return FIN_CAP.get(tid, BUDGET_USD)
if MODE == "fin": F.over = lambda arm, tid: F.SPENT[(arm, tid)]["cost"] >= fin_cap(tid)


def fin_gate(th):
    """start a frontier call only if spent + (in flight + 1) x mean call cost stays within the theorem's $ cap (no overshoot by parallel calls)."""
    while True:
        with lock:
            cap = fin_cap(th.tid)
            if F.SPENT[(th.arm, th.tid)]["cost"] >= cap: raise BudgetStop(f"t{th.tid} ${cap:.2f} reached")
            if F.SPENT[(th.arm, th.tid)]["cost"] + (FIN_INFL[th.tid] + 1) * FIN_MEAN[0] / FIN_MEAN[1] <= cap or not FIN_INFL[th.tid]:
                FIN_INFL[th.tid] += 1; return
        time.sleep(5)


def fin_call(th, kind, prompt):
    fin_gate(th)
    try: o = F.ocall(th.arm, th.tid, kind, prompt)
    finally:
        with lock: FIN_INFL[th.tid] -= 1
    with lock: FIN_MEAN[0] += sum(u["cost"] for u in (getattr(B._ouse, "all", None) or [])); FIN_MEAN[1] += 1   # this thread's call only
    return o


DIRECT_B = """You are proving one lemma of a large Lean 4 + Mathlib development (Lean v4.35.0) that you have never seen. The lemma is an open piece of a plan for the theorem `{thm}`. Below: the lists of statements from the development (available by name), the file up to the theorem, the board pieces that come right before the lemma in the checked file (each marked PROVED or NOT PROVED), and the lemma; then a progress report on the lemma.

Prove `{n}`. In its proof you may use Mathlib, the file's earlier statements, the listed statements, and the board pieces shown (a NOT PROVED piece may be used, but then it must be proved too). No other board piece is available.

Output a line `### ITEM {n}` followed by exactly one ```lean4 code block containing the lemma with its statement unchanged and a complete proof. No `sorry`, `admit`, `native_decide` or new axioms."""


def direct_prompt(th, RS, n, extra=""):
    """prompt form (B), 1 Jan ~19:10: lists + file prefix + only the board pieces the checker allows + the lemma + its progress report."""
    lib, tp, t, r = tinfo(th.x); thm = T.short(t["name"])
    pieces = "\n\n".join(f"{th.stmt(m)} := by\n  sorry  -- {'PROVED' if m in RS else 'NOT PROVED'}" for m in avail(th, n))
    return (DIRECT_B.replace("{thm}", thm).replace("{n}", n) + extra + "\n\n```lean4\n" + lib + tp + ("\n\n" + pieces if pieces else "") +
            "\n\n" + th.stmt(n) + " := by\n  sorry  -- the lemma to prove\n```\n\n" + F.report_item(th, n, RS))


def fin_direct(th, R, n, k):
    """one fresh frontier call proving open lemma n directly; checked by the trip's item rule (fps.check_item). Answers are kept; a
    resume reuses them. Form 'A' = the whole uncut board (the first calls), 'B' = direct_prompt."""
    RS = th.resolve(); os.makedirs(f"{th.A}/answers", exist_ok=True)
    afA = f"{th.A}/answers/d{R}_{th.tid}_{T.short(n)}_{k}.txt"; afB = afA[:-4] + "_B.txt"
    if os.path.exists(afA) and os.path.getsize(afA): o, form = open(afA).read(), "A"
    elif os.path.exists(afB) and os.path.getsize(afB): o, form = open(afB).read(), "B"
    else: o = fin_call(th, "fin_direct", direct_prompt(th, RS, n)); form = "B"; open(afB, "w").write(o)
    m = re.search(r"###\s*ITEM[^\n]*\n(.*?)(?=###|\Z)", o, re.S); cbs = re.findall(r"```lean4?\n(.*?)```", m.group(1) if m else o, re.S)
    if not cbs: return dict(ok=False, err="no lean block", form=form)
    kind, proof, lem, deps, err = F.check_item(th, n, cbs[-1], f"{T.short(n)}_r{R}_")
    if err or lem: return dict(ok=False, err=(err or "introduced new lemmas")[:300], form=form)
    return dict(ok=True, proof=proof, deps=deps, form=form)


def fin_pass(th, R, todo, label):
    """(a) the trained mixture, 256 samples (wide window), and (b) 2 fresh direct frontier calls, on every lemma in todo, in parallel."""
    RS0 = th.resolve(); log_ = []
    def prov(n):
        old = [y for y in jl(f"{th.A}/res.jsonl") if y["tid"] == th.tid and y.get("round") == R and y["item"] == n and y.get("phase") == "fin"]
        if old: return n, "prover", old[-1]                                           # resume: this attack finished before
        _, c = th.ctx(n); r = attack_one(th, R, n, th.stmt(n), c, 256, phase="fin")
        if not r.get("infra"): W(f"{th.A}/res.jsonl", dict(arm=th.arm, round=R, tid=th.tid, item=n, alloc=256, **r))
        return n, "prover", r
    def opus(nk):
        n, k = nk
        try: return n, f"opus{k}", fin_direct(th, R, n, k)
        except BudgetStop as e: return n, f"opus{k}", dict(ok=False, err="budget: " + str(e)[:100], budget=True)
    jobs = [n for n in todo if n not in RS0]
    with cf.ThreadPoolExecutor(max(1, len(jobs))) as ex, cf.ThreadPoolExecutor(4) as eo:   # frontier calls 4 at a time, nearest route first,
        fs = [ex.submit(prov, n) for n in jobs] + [eo.submit(opus, (n, k)) for n in jobs for k in (1, 2)]   # so the $ cap binds early
        out = [f.result() for f in fs]
    th.__init__(th.arm, th.x)
    for n, src, r in out:
        if src.startswith("opus") and r.get("ok"):
            th.tt["asm"].setdefault(n, []).append(dict(round=R, proof=r["proof"], deps=r["deps"], kind="prove", by="fin_opus")); th.save()
    th.__init__(th.arm, th.x); RS = th.resolve()
    for n in jobs:
        pr = next(r for m, s_, r in out if m == n and s_ == "prover"); op = [r for m, s_, r in out if m == n and s_.startswith("opus")]
        rec = dict(tid=th.tid, round=R, label=label, lemma=n, prover=f"{pr.get('npass')}/{pr.get('n')}", prover_byok=pr.get("byok"),
                   opus=f"{sum(r.get('ok', False) for r in op)}/{len(op)}", opus_err=[r.get("err") for r in op if not r.get("ok")],
                   opus_calls=[dict(form=r.get("form"), ok=bool(r.get("ok")), deps=r.get("deps")) for r in op],
                   proved_by=("both" if pr.get("npass") and any(r.get("ok") for r in op) else "trained prover" if pr.get("npass") else "frontier" if any(r.get("ok") for r in op) else "none"),
                   verified_on_board=n in RS)
        W(f"{th.A}/fin_lemmas.jsonl", rec); log_.append(rec)
        log(f"FIN t{th.tid} r{R} {label} {n[-45:]}: prover {rec['prover']} {rec['prover_byok'] or ''}, frontier {rec['opus']} -> {rec['proved_by']}")
    return log_


def fin_finish(th, R, routes):
    """a route whose pieces are all proved but whose assembly does not compile gets one FINISH call."""
    RS = th.resolve()
    for pid, _ in routes:
        p = th.P(pid)
        if leaves(th, RS, p) or THM in RS and RS[THM][0] == pid: continue
        head, src, ranges = th.build_src(dict(RS, **{THM: (pid, None, list(p["deps"]))}))
        rc, o = B.lean(src); errs = T.errors_after(o, head.count("\n") + 1)
        if not errs: continue
        thm = T.short(tinfo(th.x)[2]["name"])
        prompt = brief(F.COACH, th.x).replace("{n}", str(N)).replace("{R}", str(R)).replace("{thm}", thm) + FINISH1.replace("{pid}", pid).replace("{thm}", thm).replace("{err}", errs[0][1][:600]) + \
                 "\n\n```lean4\n" + plan_code(th, RS) + "\n```"
        o = fin_call(th, "fin_finish", prompt)
        cbs = re.findall(r"```lean4?\n(.*?)```", (re.search(r"###\s*FINISH[^\n]*\n(.*?)(?=###|\Z)", o, re.S) or re.match(r"(.*)", o, re.S)).group(1), re.S)
        if not cbs: continue
        rt, err = F.check_route(th, cbs[-1], R)
        if err or rt["lem"]: log(f"FIN t{th.tid} r{R} FINISH on {pid} failed: {(err or 'new lemmas')[:200]}"); continue
        fid = f"f{R}"
        while any(q["id"] == fid for q in th.plans()): fid += "b"
        th.add_plan(fid, "finish", [], rt["proof"], R, deps=rt["deps"]); th.save(); log(f"FIN t{th.tid} r{R} FINISH on {pid} compiled as {fid}")


def fin_split(th, R, n):
    RS = th.resolve()
    afA = f"{th.A}/answers/s{R}_{th.tid}_{T.short(n)}.txt"; afB = afA[:-4] + "_B.txt"
    if os.path.exists(afA) and os.path.getsize(afA): o, form = open(afA).read(), "A"
    elif os.path.exists(afB) and os.path.getsize(afB): o, form = open(afB).read(), "B"
    else: o = fin_call(th, "fin_split", direct_prompt(th, RS, n, SPLIT1.replace("{n}", n).replace("{R}", str(R)))); form = "B"; open(afB, "w").write(o)
    m = re.search(r"###\s*ITEM[^\n]*\n(.*?)(?=###|\Z)", o, re.S); cbs = re.findall(r"```lean4?\n(.*?)```", m.group(1) if m else o, re.S)
    rec = dict(tid=th.tid, round=R, label="split", lemma=n, form=form, ok=False)
    if not cbs: W(f"{th.A}/fin_lemmas.jsonl", dict(rec, err="no lean block")); return []
    kind, proof, lem, deps, err = F.check_item(th, n, cbs[-1], f"{T.short(n)}_r{R}_")
    if err: log(f"FIN t{th.tid} r{R} split of {n[-40:]} failed ({form}): {err[:200]}"); W(f"{th.A}/fin_lemmas.jsonl", dict(rec, err=err[:300])); return []
    nd = th.tt["nodes"][n]; g = nd["step"]; lst = th.tt["order"].setdefault(g, [])
    for l in lem:
        th.tt["nodes"][l["name"]] = dict(stmt=l["stmt"], plan=nd["plan"], step=g, parent=n, round=R, depth=nd["depth"] + 1)
        lst.insert(len(lst) if n == g else lst.index(n), l["name"])
    th.tt["asm"].setdefault(n, []).append(dict(round=R, proof=proof, deps=deps, kind=kind, by="fin_opus")); th.save()
    W(f"{th.A}/fin_lemmas.jsonl", dict(rec, ok=True, kind=kind, new=[l["name"] for l in lem]))
    log(f"FIN t{th.tid} r{R} split {n[-40:]} ({form}) into {len(lem)}: {[l['name'][-20:] for l in lem]}")
    return [l["name"] for l in lem]


def run_fin(x):
    arm = "FIN"; th = F.Theorem(arm, x); tid = x["tid"]
    if any(y["tid"] == tid and y.get("final") for y in jl(f"{th.A}/status.jsonl")): return
    status = dict(arm=arm, tid=tid, final=True, solved=False, stop="done")
    ph = lambda: {(y["round"], y["phase"]) for y in jl(f"{th.A}/phases.jsonl") if y["tid"] == tid}
    def step(R, phase, fn):
        if (R, phase + "@done") in ph(): return False
        fn(); W(f"{th.A}/phases.jsonl", dict(tid=tid, round=R, phase=phase + "@done")); th.__init__(arm, x)
        return solve_check(th, R, "fin_" + phase)
    try:
        fin_init(th); fams = load_fams(th); RS = th.resolve()
        routes = th.tt.setdefault("fin_routes", nearest_routes(th, RS, 3)); th.save()
        todo = []
        for _, L in routes: todo += [n for n in L if n not in todo]
        log(f"FIN t{tid} start: adapters {fams}; routes {[(p, len(L)) for p, L in routes]}; {len(todo)} open lemmas: {[n[-30:] for n in todo]}")
        if solve_check(th, RF, "fin_start"): raise StopIteration
        if step(RF + 1, "pass1", lambda: fin_pass(th, RF + 1, todo, "pass1")): raise StopIteration
        if step(RF + 1, "finish", lambda: fin_finish(th, RF + 1, routes)): raise StopIteration
        RS = th.resolve(); still = []; new = []
        for pid, _ in routes: still += [n for n in leaves(th, RS, th.P(pid)) if n not in still]
        def splits():
            with cf.ThreadPoolExecutor(max(1, len(still))) as ex: new.extend(m for L in ex.map(lambda n: fin_split(th, RF + 2, n), still) for m in L)
            th.tt["fin_new"] = new; th.save()
        if step(RF + 2, "split", splits): raise StopIteration
        th.__init__(arm, x); RS = th.resolve(); new = th.tt.get("fin_new", [])
        routes2 = [(pid, leaves(th, RS, th.P(pid))) for pid, _ in routes]; todo2 = []
        for _, L in routes2: todo2 += [n for n in L if n not in todo2]
        if step(RF + 3, "pass2", lambda: fin_pass(th, RF + 3, todo2, "pass2")): raise StopIteration
        if step(RF + 3, "finish", lambda: fin_finish(th, RF + 3, routes2)): raise StopIteration
    except StopIteration: status.update(solved=True, stop="solved")
    except BudgetStop as e:
        status.update(stop="budget", why=str(e)[:200])
        if solve_check(th, -1, "fin_final"): status.update(solved=True, stop="solved")
    th.__init__(arm, x)
    sol = [y for y in jl(f"{th.A}/solved.jsonl") if y["tid"] == tid and y.get("audit_ok")]
    if sol:                                                  # which node supplied which piece of the solve
        RS = th.resolve(); pieces = [n for n in th.all_nodes() if n in RS and uses(n, sol[-1]["src"])]
        status["pieces"] = {n: who(th, n) for n in pieces}
    status.update(spent=dict(F.SPENT[(arm, tid)]), gpu_h=round(GPU[(arm, tid)] / 3600, 3)); W(f"{th.A}/status.jsonl", status)
    log(f"=== FIN t{tid}: {status['stop']} solved={status['solved']} ${status['spent']['cost']:.2f} GPU {status['gpu_h']} h")


def fin_queue(I_):
    """run theorems in the given order as soon as their trip has ended (final status in the trip's T)."""
    order = [int(t) for t in B.arg("--order", "").split(",") if t] or [x["tid"] for x in I_]; X = {x["tid"]: x for x in I_}
    q = [t for t in order if t in X]; qlock = threading.Lock()
    def ended(t): return any(y["tid"] == t and y.get("final") for y in jl(f"{FIN_FROM}/status.jsonl"))
    def worker():
        while True:
            with qlock:
                if not q: return
                t = next((t for t in q if ended(t)), None)
                if t is not None: q.remove(t)
            if t is None: time.sleep(60); continue
            run_fin(X[t])
    with cf.ThreadPoolExecutor(B.arg("--par", 5)) as ex: [f.result() for f in [ex.submit(worker) for _ in range(B.arg("--par", 5))]]


# ---------------------------------------------------------------- R: the frontier model alone
def run_R(x):
    if x.get("kind") != "fate": return F.run_retry(x)
    sys.path.insert(0, HERE)
    import fate_s0 as S0
    arm, tid = "R", x["tid"]; t = dict(name=x["name"], stmt=x["stmt"]); prefix = x["prefix"]
    prompt = S0.FATE_BRIEF + "\n\n```lean4\n" + (prefix + "\n\n" + x["stmt"] + " := by\n  sorry")[-30000:] + "\n```"
    rec = dict(arm=arm, tid=tid, id=x.get("id"), name=x["name"], sessions=0, attempts=[], ok=False)
    while not F.over(arm, tid) and not rec["ok"]:
        rec["sessions"] += 1; hist = []
        for r in range(4):
            try: o = F.ocall(arm, tid, "retry", prompt + "".join(hist))
            except BudgetStop: break
            p = B.extract(o, x["name"])
            for k in range(4):
                ok, err = B.check(t, prefix, [p])[0]
                if not err.startswith("INFRA"): break
                time.sleep(60 * (k + 1))
            s = F.SPENT[(arm, tid)]; rec["attempts"].append(dict(session=rec["sessions"], ok=ok, usd=round(s["cost"], 3), empty=not (o or "").strip()))
            if ok:
                src = x["stmt"] + " :=" + p.rstrip() + "\n"; why = ["banned token"] if B.S.BANNED.search(B.S.strip_comments(p)) else F.compile_check(real_head(x), src, [x["name"]])
                if not why: rec.update(ok=True, proof=p, solve_usd=round(s["cost"], 3), within_cap=s["cost"] <= BUDGET_USD); break
                rec.setdefault("audit_fails", []).append(why[:3])
            hist.append(f"\n\nYour previous attempt:\n```lean4\n{x['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    rec.update(spent=dict(F.SPENT[(arm, tid)]), stop="solved" if rec["ok"] else "budget")
    W(f"{D}/R/retry.jsonl", rec); log(f"R t{tid} {x['name'][:40]}: {rec['stop']} after {len(rec['attempts'])} attempts, ${rec['spent']['cost']:.2f}")


# ---------------------------------------------------------------- report
def report():
    I_ = {x["tid"]: x for x in json.load(open(f"{D}/items.json"))}; U = collections.defaultdict(float); G = collections.defaultdict(float)
    for u in jl(f"{D}/use.jsonl"): U[(u["arm"], u["tid"])] += u["cost"]
    for y in jl(f"{D}/gpu.jsonl"): G[(y["arm"], y["tid"])] += y["secs"] / 3600
    Ls = {y["tid"]: y for y in jl(f"{D}/L/solved.jsonl") if y.get("audit_ok") and y.get("within_cap")}
    Rs = {y["tid"]: y for y in jl(f"{D}/R/retry.jsonl") if y.get("ok") and y.get("within_cap")}
    for tid, x in sorted(I_.items()):
        print(f"t{tid:3d} {x.get('id', ''):6s} {x['name'][:40]:40s} L {'SOLVED (' + Ls[tid]['path'] + ')' if tid in Ls else '-':12s} ${U[('L', tid)]:5.2f} {G[('L', tid)]:5.2f} GPU-h | "
              f"R {'SOLVED' if tid in Rs else '-':6s} ${U[('R', tid)]:5.2f}")
    both = [t for t in I_ if t in Ls and t in Rs]; lo = [t for t in I_ if t in Ls and t not in Rs]; ro = [t for t in I_ if t in Rs and t not in Ls]
    from scipy.stats import binomtest
    print(f"L {len(Ls)}/{len(I_)}, R {len(Rs)}/{len(I_)}; discordant L-only : R-only = {len(lo)} : {len(ro)}, exact McNemar p = "
          f"{binomtest(len(lo), len(lo) + len(ro)).pvalue if lo or ro else 1.0:.4f}; both {len(both)}")


def dry(x, from_dir):
    th = F.Theorem("dry", x); th.tt = None
    if from_dir: th.tt = json.load(open(os.path.join(from_dir, "trees", f"{x['tid']}.json")))
    else: th.tt = dict(plans=[], nodes={}, order={}, asm={}, plan_calls=[])
    th.tt.setdefault("refuted", {}); th.tt.setdefault("variants", {})
    lib, tp, t, r = tinfo(x); short = T.short(t["name"])
    print("=== plan prompt\n" + (brief(T.TEACH_BRIEF, x).replace("{short}", f"{short}_p0") + "\n\n```lean4\n" + (lib + tp + "\n\n" + t["stmt"] + " := by\n  sorry")[-3000:] + "\n```")[:4000])
    if th.plans():
        RS = th.resolve(); thm = short
        print("=== look-again prompt head\n" + (brief(F.COACH, x) + LOOK).replace("{thm}", thm).replace("{R}", "1")[:6000])
        print("=== plan code (tail)\n" + plan_code(th, RS)[-3000:])
        for n in [m for m in th.all_nodes() if m not in RS][:3]: print("negation:", negation(th.stmt(n), n))
    shutil.rmtree(f"{D}/dry", ignore_errors=True)


if __name__ == "__main__":
    F.load_spent(); load_gpu()
    if MODE == "report": report(); sys.exit()
    I_ = F.items(); frm = B.arg("--from-board", ""); e0f = B.arg("--e0-proofs", "").split(",")
    if MODE == "dry": dry(I_[0], frm); sys.exit()
    if MODE == "L":
        setup_servers()
        log(f"=== L on {len(I_)} items, cap ${BUDGET_USD}, {ROUNDS} rounds, N={N}, GPU cap {GPU_CAP} h, prover {PROVER.get('model')}")
        with cf.ThreadPoolExecutor(B.arg("--par", 3)) as ex: list(ex.map(lambda x: run_L(x, frm or None, e0f), I_))
        log("=== L DONE"); sys.exit()
    if MODE == "trip":
        setup_servers()
        log(f"=== trip on {len(I_)} items, cap ${BUDGET_USD} per theorem, {ROUNDS} rounds, N={N}, prover {PROVER.get('model')}")
        with cf.ThreadPoolExecutor(B.arg("--par", 13)) as ex: list(ex.map(lambda x: run_trip(x, frm, e0f), I_))
        log("=== trip DONE"); sys.exit()
    if MODE == "fin":
        setup_servers()
        log(f"=== fin on {len(I_)} items, cap ${BUDGET_USD} per theorem, order {B.arg('--order', '')}, prover window {'wide' if WIDE else '8,000 chars'}")
        fin_queue(I_); log("=== fin DONE"); sys.exit()
    if MODE == "R":
        os.makedirs(f"{D}/R", exist_ok=True); done = {y["tid"] for y in jl(f"{D}/R/retry.jsonl")}
        with cf.ThreadPoolExecutor(B.arg("--par", 4)) as ex: list(ex.map(run_R, [x for x in I_ if x["tid"] not in done]))
        sys.exit()
    print("unknown mode", MODE); sys.exit(2)
