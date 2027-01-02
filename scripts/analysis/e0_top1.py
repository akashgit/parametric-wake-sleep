"""Sampling at top_p 1.0 on the 118 plan-completing open lemmas (approved 2 Jan 2027 ~08:10, GPU + Lean only, no frontier calls; ledger #57).
Question: does nucleus sampling at top_p 0.95 (E0's setting; 0 hits on these lemmas in 278,784 E0 draws) hide the plan-completing lemmas?
An unconfirmed lead (the review found the rare first move of the t40 proof cut by the nucleus), tested at a fixed equal budget, not a fix.
  lemmas  runs/bp/rt/E0/pivotal118.json (the review's impact analysis: each would complete a plan on its theorem's re-checked board)
  arms    base (untrained 7B), A (self-distillation adapter of the theorem), C (GRPO), D (PKPO; RL arms: the fold run that did not train on
          the lemma's fold, as in E0); 256 tries per lemma and arm, temperature 1, top_p 1.0, E0's prompt for the lemma (unchanged)
  check   E0's strict checker (no error, no sorry warning, standard axioms) in the VERIFIED-ONLY context: the file prefix + only the pieces
          verified on the final loop board under the substitute-then-re-check rule (ledger #50; e0_audit.vctx); an accepted proof with
          exact?/apply? is also replaced by Lean's term and re-checked there (recorded)
    E0_LEAN_HOSTS_FILE=runs/bp/rt/E0/top1_hosts.txt python3 scripts/analysis/e0_top1.py [--arms base,A] [--per-url 2]
  extra   G32 (untrained Goedel-Prover-V2-32B, labelled extra, not in the four-arm comparison): 64 tries per lemma at top_p 1.0, its own
          prompt and 32,768-token limit, paired with its top_p 0.95 pass at 64 tries (goedel_p1.jsonl); added 2 Jan ~08:50 so its idle
          servers do real work
  -> runs/bp/rt/E0/attack_top1.jsonl (one row per arm and lemma, every accepted distinct proof kept), top1_hits.jsonl, top1_servers.json
     (the arm -> server map, re-read every 60 s so servers can be added while it runs)"""
import collections, concurrent.futures as cf, json, os, random, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_a = list(sys.argv); sys.argv = [sys.argv[0]]
import e0_audit as AU
sys.argv = _a
E0, B, F = AU.E0, AU.B, AU.F
E0.CACHE_F = os.path.join(E0.OUT, "top1_check_cache.jsonl"); E0.CACHE.clear(); E0.load_cache()
OUT = os.path.join(E0.OUT, "attack_top1.jsonl"); HITS = os.path.join(E0.OUT, "top1_hits.jsonl"); SRV = os.path.join(E0.OUT, "top1_servers.json")
N = 256; TOP_P = 1.0; lock = threading.Lock()
NARM = {"G32": 64}; MAXTOK = {"G32": 32768}
ARMS = [a for a in B.arg("--arms", "base,A,C,D").split(",") if a]; PER_URL = B.arg("--per-url", 2)


def servers():
    try: return json.load(open(SRV))
    except Exception: return {}


def targets(arm, tid, x):
    S = servers(); m = {"base": None, "G32": None, "A": f"A_t{tid}", "C": f"C_t{tid}_f{1 - x['fold']}", "D": f"D_t{tid}_f{1 - x['fold']}"}[arm]
    if arm in ("base", "G32"): return [tuple(t) for t in S.get(arm, [])]
    return [(u, m) for u in S.get("adapters", {}).get(m, [])]


SEM = collections.defaultdict(lambda: threading.Semaphore(PER_URL))


def sample_any(arm, tid, x):
    while True:
        T = targets(arm, tid, x)
        if not T: time.sleep(60); continue
        random.shuffle(T)
        for u, m in T:
            if SEM[u].acquire(blocking=False):
                try: return (u, m) + tuple(E0._sample(u, m, E0.arm_prompt(arm, x), NARM.get(arm, N), MAXTOK.get(arm, 6000), TOP_P))
                finally: SEM[u].release()
        time.sleep(3)


def main():
    if "G32" in ARMS: E0.load_servers()                     # its prompt style ('goedel') comes from servers.json
    Bd = E0.load_boards(); X = {(t, x["name"]): x for t, b in Bd.items() for x in b["lemmas"]}
    P = [(int(y["tid"]), y["lemma"]) for y in json.load(open(os.path.join(E0.OUT, "pivotal118.json")))]
    assert all(k in X and X[k]["status"] == "open" for k in P), "pivotal lemma not an open E0 lemma"
    R = AU.board_rs(sorted({t for t, _ in P})); TH = {t: F.Theorem("loop", E0.ITEMS[t]) for t in R}
    done = {(y["arm"], y["tid"], y["lemma"]) for y in E0.jl(OUT) if not y.get("infra")}
    jobs = [(a, t, n) for a in ARMS for (t, n) in P if (a, t, n) not in done]
    random.Random(7).shuffle(jobs); jobs.sort(key=lambda j: ARMS.index(j[0]))     # base first (the idle-notice server), shuffled within arm
    print(f"{len(P)} lemmas x {len(ARMS)} arms: {len(jobs)} jobs at top_p {TOP_P}, {N} tries each", flush=True)
    chk = cf.ThreadPoolExecutor(int(os.environ.get("TOP1_CHECKS", 40)))

    def check(job, u, m, outs, gen, t0):
        a, t, n = job; x = X[(t, n)]; vc, keep = AU.vctx(TH[t], set(R[t]), n)
        cands = [B.extract(o, n) for o in outs]; mult = collections.Counter(c.strip() for c in cands if c); dist = sorted(mult)
        r = E0.check_cached(n, x["stmt"], vc, dist)
        if any(v is None for v in r):
            E0.W(OUT, dict(arm=a, tid=t, lemma=n, infra=True, why="lean unavailable")); return
        okd = [d for d, (ok, _) in zip(dist, r) if ok]; c = sum(mult[d] for d in okd)
        subst = {}
        for d in okd:
            if AU.SEARCH.search(B.S.strip_comments(d)):
                s = AU.substitute(n, x["stmt"], vc, d); subst[d] = None if s is None else dict(proof=s[0], note=s[1][:300], ran=s[3] > 0)
        rec = dict(arm=a, tid=t, lemma=n, model=m, url=u, top_p=TOP_P, temperature=1.0, n=NARM.get(a, N), c=c, distinct=len(dist), distinct_ok=len(okd),
                   proofs=okd, subst=subst, ctx="verified-only", n_facts=len(keep), gen_tokens=gen, secs=round(time.time() - t0))
        E0.W(OUT, rec)
        if c:
            E0.W(HITS, rec); print(f"*** HIT {a} t{t} {n}: {c}/{rec['n']} ({len(okd)} distinct)", flush=True)
        print(f"{a:4s} t{t:<2} {n[-48:]:48s} {c}/{rec['n']} ({len(okd)}/{len(dist)} distinct) {rec['secs']}s", flush=True)

    def one(job):
        a, t, n = job; t0 = time.time()
        try: u, m, outs, gen = sample_any(a, t, X[(t, n)])
        except Exception as e:
            E0.W(OUT, dict(arm=a, tid=t, lemma=n, infra=True, why=str(e)[:200])); return
        chk.submit(check, job, u, m, outs, gen, t0)

    with cf.ThreadPoolExecutor(int(os.environ.get("TOP1_SAMPLERS", 24))) as ex: list(ex.map(one, jobs))
    chk.shutdown(wait=True)
    Y = [y for y in E0.jl(OUT) if not y.get("infra")]
    print("done:", {a: (sum(1 for y in Y if y["arm"] == a), sum(1 for y in Y if y["arm"] == a and y["c"] > 0)) for a in ARMS}, flush=True)


if __name__ == "__main__":
    main()
