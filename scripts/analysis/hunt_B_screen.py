"""Track B: sample a prover on outside problems and Lean-check every sample (same NOCOT prompt as all earlier prover runs).

    python3 hunt_B_screen.py --out FILE --servers model@port,model@port [--n 32] [--chunk 32] [--keys FILE] [--max-pass K]
                             [--conc 12] [--confirm-all]

Writes one record per (problem, chunk) to FILE (append; resumable: chunks already present are skipped, keyed by chunk index):
  key, chunk, n, model, npass_batch (passed the batch compile), nconf (confirmed alone), passes (unique passing proofs),
  fails (up to 3 failing proofs with Lean's errors), gen (generated tokens), infra.
`--max-pass K`: stop sampling a problem once K samples have passed in earlier chunks (screen mode).
`--confirm-all`: confirm every batch pass alone (exact k/N); default confirms <= 2 per chunk (bpwake.check), and npass_batch is
the (near-exact) rate. Keys file: one key per line; default = every problem that compiles.
"""
import concurrent.futures as cf, json, os, re, sys, threading, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B


def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


OUTF = arg("--out", ""); N = arg("--n", 32); CH = arg("--chunk", 32); MAXP = arg("--max-pass", 0); CONC = arg("--conc", 12)
SERVERS = [s.split("@") for s in arg("--servers", "bpbase5g2@8322").split(",")]
for m, port in SERVERS: B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=m)
P = {p["key"]: p for p in HC.load_problems()}
keys = [l.strip() for l in open(arg("--keys", ""))] if "--keys" in sys.argv else list(P)
keys = [k for k in keys if k in P]
if "--shard" in sys.argv:          # --shard i/k: a stable split of the keys (one process per Lean host)
    import zlib
    si, sk = map(int, arg("--shard", "0/1").split("/")); keys = [k for k in keys if zlib.crc32(k.encode()) % sk == si]
done = collections.defaultdict(set); npass = collections.Counter()
if os.path.exists(OUTF):
    for l in open(OUTF):
        r = json.loads(l)
        if r.get("infra"): continue
        done[r["key"]].add(r["chunk"]); npass[r["key"]] += r["npass_batch"]
lock = threading.Lock(); inflight = collections.Counter()


def server():
    with lock:
        m = min(SERVERS, key=lambda s: inflight[s[0]])[0]; inflight[m] += 1
    return m


def job(key, c):
    if MAXP and npass[key] >= MAXP: return
    p = P[key]; m = server()
    try:
        prompt = B.NOCOT.format(name=p["name"], code=(p["prefix"] + "\n\n" + p["stmt"] + " := by\n  sorry")[-8000:])
        outs = B.prover(m, prompt, CH); gen = getattr(B._puse, "last", {}).get("gen", 0)
    finally:
        with lock: inflight[m] -= 1
    proofs = [B.extract(o, p["name"]) for o in outs]
    uniq, idx = HC.dedup_proofs(proofs)
    res_u = (HC.check_all if "--confirm-all" in sys.argv else B.check)(p, p["prefix"], uniq)
    res = [res_u[j] for j in idx]
    infra = any(e.startswith("INFRA") for _, e in res) or all(not o for o in outs)    # all-empty = the server failed, never a real 0/N
    nb = sum(1 for ok, e in res if ok or e == "not confirmed (enough passes)")
    nc = sum(1 for ok, e in res if ok)
    passes = sorted({uniq[j] for j, (ok, e) in enumerate(res_u) if ok or e == "not confirmed (enough passes)"}, key=len)
    fails = [dict(proof=uniq[j], err=e[:1200]) for j, (ok, e) in enumerate(res_u) if not ok and e != "not confirmed (enough passes)" and uniq[j]][:3]
    rec = dict(key=key, chunk=c, n=CH, model=m, npass_batch=nb, nconf=nc, nuniq=len(uniq), passes=passes[:20], fails=fails, gen=gen,
               infra=infra, t=time.strftime("%H:%M:%S"))
    with lock:
        npass[key] += nb
        with open(OUTF, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    jobs = [(k, c) for c in range(N // CH) for k in keys if c not in done[k]]    # chunk-major: every problem gets chunk 0 first
    print(f"{len(keys)} problems, {len(jobs)} chunks of {CH} to run on {SERVERS}", flush=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(CONC * len(SERVERS)) as ex:
        fs = [ex.submit(job, k, c) for k, c in jobs]
        for i, f in enumerate(cf.as_completed(fs)):
            try: f.result()
            except Exception as e: print("ERR", repr(e)[:300], flush=True)
            if i % 50 == 0: print(f"{i}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    print("DONE", flush=True)
