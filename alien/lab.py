"""Alien-mathematics lab driver: module (prover) and Opus attempts on a theorem split, Lean-verified.

    python lab.py prover THEORY_DIR SPLIT OUT.jsonl --url http://localhost:8310/v1 --model alien [--n 8] [--per-depth K] [--names FILE]
    python lab.py opus   THEORY_DIR SPLIT OUT.jsonl [--batch 5] [--rounds 2] [--per-depth K] [--max-calls N] [--names FILE] [--par 6]
    python lab.py report OUT1.jsonl [OUT2.jsonl ...]

Records (one per theorem): name, depth, ok, proofs (verified bodies), errs (a few Lean errors), and for Opus the round.
Resume-safe: theorems already in OUT are skipped. Opus calls are counted in runs/alien/opus_calls.log (hard cap 300).
"""
import collections, concurrent.futures as cf, fcntl, json, os, random, subprocess, sys, threading, time, urllib.request
from common import ROOT, Theory, check_many, clean, extract, prover_prompt

OPUS_LOG = f"{ROOT}/runs/alien/opus_calls.log"; OPUS_CAP = 300
lock = threading.Lock()


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def select(theory, split):
    T = theory.theorems(split)
    if "--names" in sys.argv:
        names = set(json.load(open(arg("--names", ""))))
        T = [t for t in T if t["name"] in names]
    k = arg("--per-depth", 0)
    if k:
        by = collections.defaultdict(list)
        for t in T: by[t["depth"]].append(t)
        T = [t for d in sorted(by) for t in by[d][:k]]
    return T


def load(path):
    return {json.loads(l)["name"]: json.loads(l) for l in open(path)} if os.path.exists(path) else {}


def write(path, rec):
    with lock, open(path, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ---------- module ----------
def sample(url, model, prompt, n, max_tokens=3072, temperature=1.0):
    body = json.dumps(dict(model=model, messages=[{"role": "user", "content": prompt}], n=n, temperature=temperature,
                           top_p=0.95, max_tokens=max_tokens)).encode()
    for attempt in range(30):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url + "/chat/completions", body, {"Content-Type": "application/json"}), timeout=1800))
            return [c["message"]["content"] or "" for c in r["choices"]]
        except Exception as e:
            time.sleep(20)
    return [""] * n


def prover_main():
    tdir, split, out = sys.argv[2:5]
    th = Theory(tdir); url, model, n = arg("--url", "http://localhost:8310/v1"), arg("--model", "alien"), arg("--n", 8)
    T = select(th, split); done = load(out)
    todo = [t for t in T if t["name"] not in done]
    print(f"prover {model}: {len(T)} theorems, {len(todo)} to do", flush=True)
    t0 = time.time(); cnt = [0, 0]

    def one(t):
        outs = sample(url, model, prover_prompt(th, t), n)
        proofs = [extract(o, t["name"]) for o in outs]
        cleaned = [clean(p) for p in proofs]
        extra = [c for p, c in zip(proofs, cleaned) if c is not None and c != p]
        res = check_many(th, [(t, proofs), (t, extra)])
        good = [p for p, (ok, _) in zip(proofs, res[0]) if ok]
        good_clean = [p for p, (ok, _) in zip(extra, res[1]) if ok]
        errs = [m for ok, m in res[0] if not ok and m][:3]
        rec = dict(name=t["name"], depth=t["depth"], ok=bool(good), ok_lenient=bool(good or good_clean),
                   npass_batch=sum(1 for ok, m in res[0] if ok or m.startswith("not confirmed")),
                   proofs=good, proofs_lenient=good_clean, errs=errs, nextract=sum(p is not None for p in proofs),
                   infra=any("INFRA" in m for _, m in res[0]), lens=[len(o) for o in outs])
        write(out, rec)
        with lock:
            cnt[0] += 1; cnt[1] += rec["ok"]
            if cnt[0] % 20 == 0: print(f"  {cnt[0]}/{len(todo)} solved {cnt[1]} ({time.time() - t0:.0f}s)", flush=True)

    with cf.ThreadPoolExecutor(arg("--par", 24)) as ex: list(ex.map(one, todo))
    print("DONE", flush=True)


# ---------- Opus ----------
OPUS_BRIEF = """You are proving theorems in a small algebraic theory written in Lean 4 (core Lean v4.35.0, no Mathlib). You have never seen this theory: it is newly invented. Below is the theory (a class with its operations, notation and axioms), followed by {k} theorems to prove. Every theorem is true and follows from the axioms by equational reasoning.

Rules: use only the axioms (inside the namespace they are available by their short names, e.g. `{ax0}`); no `sorry`, `admit`, `decide`, `native_decide`, `grind`, `omega`, `simp_all` or new axioms; do not change any statement. `rw`, `simp only [...]`, `calc`, `exact`, `Eq.trans`, `congrArg` and term proofs are fine. Lean notes: `rw [h]` rewrites every instance of the first match of `h`'s left side in the goal (both sides of the equation), and you can instantiate an axiom explicitly, e.g. `rw [{ax0} a b]`; `rw [← h]` rewrites right-to-left.

Output, for each theorem, one ```lean4 code block containing the theorem statement exactly as given followed by `:=` and its proof."""


def opus_calls():
    return sum(1 for _ in open(OPUS_LOG)) if os.path.exists(OPUS_LOG) else 0


def opus(prompt, tag):
    with lock:
        if opus_calls() >= OPUS_CAP: return None
        with open(OPUS_LOG, "a") as f: f.write(json.dumps(dict(t=time.strftime("%H:%M:%S"), tag=tag, chars=len(prompt))) + "\n")
    try:
        r = subprocess.run(["claude", "-p", prompt, "--model", "opus", "--tools", "", "--output-format", "text"],
                           capture_output=True, text=True, cwd="/tmp", stdin=subprocess.DEVNULL, timeout=2400)
        return r.stdout if r.returncode == 0 else ""
    except subprocess.TimeoutExpired: return ""


def opus_main():
    tdir, split, out = sys.argv[2:5]
    th = Theory(tdir); B, rounds, maxc = arg("--batch", 5), arg("--rounds", 2), arg("--max-calls", 300)
    T = select(th, split); done = load(out)
    todo = [t for t in T if t["name"] not in done]
    if "--shuffle" in sys.argv: random.Random(0).shuffle(todo)
    else: todo.sort(key=lambda t: (t["depth"], t["name"]))
    batches = [todo[i:i + B] for i in range(0, len(todo), B)]
    used0 = opus_calls(); print(f"opus: {len(T)} theorems, {len(todo)} to do in {len(batches)} batches; calls used so far {used0}", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)) + "/opus_raw", exist_ok=True)
    stop = threading.Event()

    def one(bi, batch):
        if stop.is_set() or opus_calls() - used0 >= maxc: stop.set(); return
        brief = OPUS_BRIEF.format(k=len(batch), ax0=th.th["axnames"][1])
        base = brief + "\n\n```lean4\n" + th.header + th.footer + "```\n\nTheorems:\n\n" + "\n\n".join(f"```lean4\n{th.stmt(t)} := by\n  sorry\n```" for t in batch)
        prompt = base; left = list(batch); hist = {}
        for r in range(1, rounds + 1):
            if r > 1 and (opus_calls() - used0 >= maxc): break
            o = opus(prompt, f"{split}:{bi}:r{r}")
            if o is None: stop.set(); break
            with open(os.path.dirname(os.path.abspath(out)) + f"/opus_raw/{os.path.basename(out)}.{bi}.r{r}.txt", "w") as f: f.write(prompt + "\n\n=====\n\n" + o)
            proofs = [extract(o, t["name"]) for t in left]
            res = check_many(th, [(t, [p]) for t, p in zip(left, proofs)])
            nxt = []
            for t, p, rr in zip(left, proofs, res):
                ok, msg = rr[0]
                if ok: write(out, dict(name=t["name"], depth=t["depth"], ok=True, round=r, proofs=[p], errs=hist.get(t["name"], [])))
                else: nxt.append(t); hist.setdefault(t["name"], []).append(dict(proof=p, err=msg[:1500]))
            left = nxt
            if not left: break
            fb = "\n\n".join(f"Theorem `{t['name']}`, your attempt:\n```lean4\n{th.stmt(t)} :={(hist[t['name']][-1]['proof'] or ' (no proof found in your answer)').rstrip()}\n```\nLean reported:\n```\n{hist[t['name']][-1]['err'] or 'no proof extracted'}\n```" for t in left)
            prompt = base + "\n\nYour previous answer did not prove these theorems:\n\n" + fb + "\n\nFix them. Output one ```lean4 code block per theorem (statement exactly as given, then `:=` and the proof) for these theorems only."
        for t in left: write(out, dict(name=t["name"], depth=t["depth"], ok=False, round=None, proofs=[], errs=hist.get(t["name"], [])))
        print(f"  batch {bi}: {len(batch) - len(left)}/{len(batch)} solved; calls used {opus_calls()}", flush=True)

    with cf.ThreadPoolExecutor(arg("--par", 6)) as ex: list(ex.map(lambda a: one(*a), enumerate(batches)))
    print("DONE", flush=True)


def report_main():
    for p in [a for a in sys.argv[2:] if a.endswith(".jsonl")]:
        R = load(p); by = collections.defaultdict(lambda: [0, 0])
        key = "ok_lenient" if "--lenient" in sys.argv else "ok"
        for r in R.values(): by[r["depth"]][0] += 1; by[r["depth"]][1] += r.get(key, r["ok"])
        tot = sum(v[0] for v in by.values()); ok = sum(v[1] for v in by.values())
        print(f"{os.path.basename(p):40s} " + "  ".join(f"d{d}: {v[1]}/{v[0]}" for d, v in sorted(by.items())) + f"  | all {ok}/{tot}")


if __name__ == "__main__":
    dict(prover=prover_main, opus=opus_main, report=report_main)[sys.argv[1]]()
