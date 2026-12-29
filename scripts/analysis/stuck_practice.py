"""P1: practice protocols on Opus-stuck steps (runs/bp/stuck_pool.jsonl from stuck_pool.py), at equal samples per step.
Every protocol gets FRESH samples on the same steps, with the same prompt as round practice (bpteach.practice: the file prefix with
earlier proofs elided, the ladder's earlier steps as `sorry` facts, library statements). Candidates are Lean-checked in batches of
--chunk; per-sample pass bits are stored (a batch pass beyond the 2 confirmed ones counts) for pass@k curves.
  --models NAME@PORT,...   one model on several ports (same NAME) = load balancing; K distinct NAMEs = a population: each member
                           gets n/K samples of every step (equal total samples)
  --icl FILE               jsonl {key, step, examples: [text]}: the examples go in the prompt (in-context version of a protocol)
  --retrieve K --retrieve-data D   the K most similar verified proofs (BM25), never a proof of the step's own statement
  --steps-list FILE        only these (key, step) pairs;  --shard i/k: stable-hash shard (one process per Lean host)
  --adapter-by-file        sample each step from its file's LoRA adapter (P1(d), served on the given servers; ttt_data.py ids)
    LEAN_REMOTE=wsp5.minic BP_SLOTS=56 LEAN_THREADS=2 python stuck_practice.py TAG --models bpc3@8308 --n 64 [--par 8]
        -> runs/bp/p1/TAG.jsonl (one record per step; resumable) and runs/bp/p1/cands/TAG.jsonl (every candidate)
    python stuck_practice.py --compare TAG_A TAG_B [...]      (paired table + sign test, per run and pooled)"""
import concurrent.futures as cf, itertools, json, math, os, re, sys, threading, zlib
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
P1 = os.path.join(B.ROOT, "runs/bp/p1"); os.makedirs(f"{P1}/cands", exist_ok=True)
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def first_recs(tag):
    """step -> record (first non-INFRA record per step)."""
    out = {}
    for x in jl(f"{P1}/{tag}.jsonl"):
        if not x.get("infra"): out.setdefault((x["key"], x["step"]), x)
    return out


def sign_p(a, b):
    n = a + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


if "--compare" in sys.argv:
    tags = sys.argv[sys.argv.index("--compare") + 1:]; R = {t: first_recs(t) for t in tags}
    common = set.intersection(*(set(r) for r in R.values())); run = {s: R[tags[0]][s]["run"] for s in common}
    print(f"{len(common)} steps attempted by all of {', '.join(tags)}")
    for t in tags:
        per = {}
        for s in common: per.setdefault(run[s], []).append(R[t][s]["ok"])
        print(f"  {t:28s} cracked {sum(R[t][s]['ok'] for s in common):3d}   " + "  ".join(f"{k} {sum(v)}/{len(v)}" for k, v in sorted(per.items())))
    for a, b in itertools.combinations(tags, 2):
        oa = sum(R[a][s]["ok"] and not R[b][s]["ok"] for s in common); ob = sum(R[b][s]["ok"] and not R[a][s]["ok"] for s in common)
        print(f"  {a} vs {b}: only-{a} {oa} : only-{b} {ob}   sign p = {sign_p(oa, ob):.3g}")
    sys.exit()

TAG = sys.argv[1]; N = B.arg("--n", 64); CH = B.arg("--chunk", 16); OUT = f"{P1}/{TAG}.jsonl"; CAND = f"{P1}/cands/{TAG}.jsonl"
models = {}                     # population member (GROUP) -> servers; GROUP=SERVED@PORT pools differently named servers of one model
for m in B.arg("--models", "").split(","):
    mt = 6000
    if "#" in m: m, mt = m.split("#"); mt = int(mt)          # SERVER#MAXTOK: e.g. a reasoning prover (Goedel-Prover-V2) needs more
    g, sv = m.split("=") if "=" in m else (m.split("@")[0], m); served, port = sv.split("@")
    models.setdefault(g, []).append(sv); B.ARMS[sv] = dict(url=f"http://localhost:{port}/v1", model=served, max_tokens=mt)
K = len(models); assert K and N % K == 0, "n must split evenly over the population"
rr = {g: itertools.cycle(svs) for g, svs in models.items()}; rrl = threading.Lock()
pool = jl(B.arg("--pool", os.path.join(B.ROOT, "runs/bp/stuck_pool.jsonl")))
if B.arg("--steps-list", ""):
    keep = {(x["key"], x["step"]) for x in jl(B.arg("--steps-list", ""))}; pool = [x for x in pool if (x["key"], x["step"]) in keep]
if B.arg("--runs", ""): pool = [x for x in pool if x["run"] in B.arg("--runs", "").split(",")]     # e.g. a specialist on its own area
if B.arg("--shard", ""):
    si, sn = B.arg("--shard", "").split("/"); si = {int(v) for v in si.split(",")}       # "0,1,2/6": several shards in one process
    pool = [x for x in pool if zlib.crc32((x["key"] + "|" + x["step"]).encode()) % int(sn) in si]
done = set(first_recs(TAG)); pool = [x for x in pool if (x["key"], x["step"]) not in done][:B.arg("--limit", 10 ** 6)]
if "--reverse" in sys.argv: pool = pool[::-1]       # a helper worker on the same shards starts from the other end
ICL = {(x["key"], x["step"]): x["examples"] for x in jl(B.arg("--icl", ""))} if B.arg("--icl", "") else None
KR = B.arg("--retrieve", 0)
if KR:
    sys.path.insert(0, "/tmp/pc/idx"); from common import SparseBM25
    EX = [json.loads(l)["response"] for l in open(B.arg("--retrieve-data", ""))]; BM = SparseBM25([e.split(":=")[0] for e in EX])
RUNS = {}
def run_data(run):
    if run not in RUNS:
        rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, targets = T.load(rd)
        RUNS[run] = dict(tasks=tasks, order=order, I=I, fb=fb, TK={key(t): t for t in tasks},
                         L={r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")})
    return RUNS[run]
for r in {x["run"] for x in pool}: run_data(r)
lock = threading.Lock()
print(f"{TAG}: {len(pool)} steps to do, n={N}, population {dict((k, len(v)) for k, v in models.items())}", flush=True)
for g, svs in models.items():
    for sv in svs:
        if not T.served(sv): print(f"ABORT: {sv} ({g}) is not served", flush=True); sys.exit(2)


def prompt_for(x):
    D = run_data(x["run"]); t = D["TK"][x["key"]]; r = D["L"][x["key"]]; i = x["idx"]; nm, stmt = r["steps"][i]
    prefix, _ = T.context(t, D["tasks"], D["order"]); lib = T.libtext(D["I"], D["fb"][x["key"]]["top"])
    ctx = prefix + ("\n\n" + "\n\n".join(s + " := by\n  sorry" for _, s in r["steps"][:i]) if i else "")
    p = T.step_prompt(lib, ctx, nm, stmt)
    if ICL is not None and ICL.get((x["key"], nm)):
        p = "Verified proofs of related statements from this development (for reference):\n\n" + "\n\n".join(ICL[(x["key"], nm)]) + "\n\n" + p
    if KR:
        import numpy as np
        own = re.sub(r"\s+", " ", stmt.split(":=")[0]).strip()
        top = [EX[j] for j in np.argsort(-BM.scores(stmt), kind="stable")[:KR + 8] if own not in re.sub(r"\s+", " ", EX[j])][:KR]
        p = "Verified proofs of similar statements from this development (for reference):\n\n" + "\n\n".join(top) + "\n\n" + p
    return p, ctx, nm, stmt


def srv(sv, x):
    """--adapter-by-file: the request goes to the per-file LoRA adapter (served name = file id, see ttt_data.py) on that server."""
    if "--adapter-by-file" not in sys.argv: return sv
    import hashlib
    a = x["run"] + "_" + hashlib.md5(x["key"].split("::")[0].encode()).hexdigest()[:8]; port = sv.split("@")[1]; k = f"{a}@{port}"
    if k not in B.ARMS: B.ARMS[k] = dict(url=f"http://localhost:{port}/v1", model=a)
    return k


def one(x):
    if (x["key"], x["step"]) in first_recs(TAG): return          # another worker (e.g. a --reverse helper) did it meanwhile
    try:
        p, ctx, nm, stmt = prompt_for(x)
        jobs = []                      # (population member, server) per chunk
        for m in models:
            for _ in range(N // K // CH):
                with rrl: jobs.append((m, next(rr[m])))
        rem = (N // K) % CH
        with cf.ThreadPoolExecutor(len(jobs) + K) as ex:
            outs = list(ex.map(lambda j: (j[0], B.prover(srv(j[1], x), p, j[2])), [(m, pt, CH) for m, pt in jobs] +
                               ([(m, next(rr[m]), rem) for m in models] if rem else [])))
        cands = [(m, B.extract(o, nm)) for m, os_ in outs for o in os_]
        if not any(c for _, c in cands) and not any(o.strip() for _, os_ in outs for o in os_): raise RuntimeError("INFRA: no prover output")
        uniq = list(dict.fromkeys((pp or "").strip() for _, pp in cands))      # Lean-check each distinct candidate once
        chunks = [uniq[i:i + CH] for i in range(0, len(uniq), CH)]
        with cf.ThreadPoolExecutor(max(1, len(chunks))) as ex:
            res = list(ex.map(lambda c: B.check(dict(name=nm, stmt=stmt), ctx, [pp or None for pp in c]), chunks))
        if any(w.startswith("INFRA") for rr_ in res for _, w in rr_): raise RuntimeError("INFRA: " + next(w for rr_ in res for _, w in rr_ if w.startswith("INFRA"))[:150])
        U = dict(zip(uniq, (v for rr_ in res for v in rr_)))
        flat = [U[(pp or "").strip()] for _, pp in cands]
        bits = [bool(ok or w == "not confirmed (enough passes)") for ok, w in flat]
        good = [cands[j][1] for j, (ok, _) in enumerate(flat) if ok]
        rec = dict(run=x["run"], key=x["key"], step=nm, tag=TAG, n=len(cands), ok=bool(good), npass=sum(bits), bits="".join("1" if b else "0" for b in bits),
                   by=[cands[j][0] for j, b in enumerate(bits) if b], proofs=sorted(set(g.strip() for g in good), key=len)[:4],
                   models=[m for m, _ in cands], why="" if good else next((w for _, w in flat if w), "")[:200])
        with lock:
            with open(CAND, "a") as f: f.write(json.dumps(dict(key=x["key"], step=nm, tag=TAG, cands=[[m, c] for m, c in cands], why=[w[:300] for _, w in flat])) + "\n")
    except Exception as e:
        rec = dict(run=x["run"], key=x["key"], step=x["step"], tag=TAG, ok=False, infra=True, why=str(e)[:200])
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(TAG, x["run"], x["step"], "CRACKED" if rec["ok"] else ("INFRA " + rec["why"][:80] if rec.get("infra") else "-"), rec.get("npass", ""), flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 8)) as ex: list(ex.map(one, pool))
print("DONE", TAG, flush=True)
