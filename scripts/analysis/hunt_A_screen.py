"""Track A prover screens on runs/bp/hunt/A/cands.jsonl: fresh samples from a served prover with the candidate's exact stored prompt,
every distinct candidate Lean-checked in the candidate's check context (bpwake.check: batch compile, passing ones confirmed alone).
    python3 scripts/analysis/hunt_A_screen.py TAG --arms bpbase5g0@8320,bpbase5g1@8321,bpbase5g2@8322 --n 256 [--stop-first]
           [--ids FILE (one id per line)] [--src clean|v23] [--par 24] [--chunk 32] [--prev TAG (add to an earlier screen: only ids
           with 0 passes there)]
  --stop-first: check the distinct candidates in chunks, one chunk at a time, and stop at the first chunk with a confirmed pass
                (a screen that only needs to know "solved or not"); npass is then a lower bound (marked stopped=True).
  Without it, every distinct candidate is checked; npass counts samples whose candidate passed (confirmed alone, or batch-passed
  beyond the 2 confirmations bpwake.check makes: "not confirmed (enough passes)").
  -> runs/bp/hunt/A/screen_TAG.jsonl (resumable: ids already there without infra are skipped)"""
import concurrent.futures as cf, itertools, json, os, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); TAG = sys.argv[1]; OUT = f"{A}/screen_{TAG}.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
N, CH, REQ = B.arg("--n", 256), B.arg("--chunk", 32), B.arg("--req", 32)
STOP = "--stop-first" in sys.argv
C = jl(f"{A}/cands.jsonl")
if B.arg("--src", ""): C = [c for c in C if c["src"] == B.arg("--src", "")]
if B.arg("--ids", ""): keep = [l.strip() for l in open(B.arg("--ids", "")) if l.strip()]; ki = {k: i for i, k in enumerate(keep)}; C = sorted([c for c in C if c["id"] in ki], key=lambda c: ki[c["id"]])
if B.arg("--prev", ""):
    P = {}
    for y in jl(f"{A}/screen_{B.arg('--prev', '')}.jsonl"):
        if not y.get("infra"): P[y["id"]] = y
    C = [c for c in C if c["id"] in P and P[c["id"]]["npass"] == 0]
if B.arg("--prev-pass", ""):                                   # only ids that PASSED an earlier screen (e.g. the trained screen)
    P = {y["id"]: y for y in jl(f"{A}/screen_{B.arg('--prev-pass', '')}.jsonl") if not y.get("infra")}
    C = [c for c in C if c["id"] in P and P[c["id"]]["npass"] > 0]
done = {y["id"] for y in jl(OUT) if not y.get("infra")}
C = [c for c in C if c["id"] not in done]
import hashlib
CL = f"{A}/claims/{TAG}"; os.makedirs(CL, exist_ok=True)      # several processes (one per Lean host) share the queue: an item is taken by
if "--clear-claims" in sys.argv:                               # creating its claim file first (O_EXCL); --clear-claims after a crash
    for f in os.listdir(CL): os.remove(f"{CL}/{f}")
def claim(i):
    try: os.close(os.open(f"{CL}/" + hashlib.md5(i.encode()).hexdigest(), os.O_CREAT | os.O_EXCL)); return True
    except FileExistsError: return False
servers = []
for m in B.arg("--arms", "").split(","):
    nm, port = m.split("@"); B.ARMS[m] = dict(url=f"http://localhost:{port}/v1", model=nm); servers.append(m)
import bpteach as T
for s in servers:
    if not T.served(s): print("ABORT: not served", s, flush=True); sys.exit(2)
rr = itertools.cycle(servers); rrl = threading.Lock(); lock = threading.Lock(); OUTS = {s_: 0 for s_ in servers}
print(f"screen {TAG}: {len(C)} candidates, n={N}, arms {servers}, stop_first={STOP}", flush=True)


def one(c):
    if not claim(c["id"]): return
    t0 = time.time(); nm, st = c["step"], c["stmt"]
    try:
        def go(k):
            with rrl: sv = min(servers, key=lambda s_: (OUTS[s_], next(rr) == s_)); OUTS[sv] += k     # least outstanding samples first
            try: B._puse.last = None; o = B.prover(sv, c["prompt"], k); return o, (B._puse.last or {}).get("gen", 0)
            finally:
                with rrl: OUTS[sv] -= k
        WAVE = B.arg("--wave", N) if STOP else N          # stop-first: sample in waves; stop sampling at the first wave with a confirmed pass
        outs, gen, cands, U, stopped, nonempty = [], 0, [], {}, False, []
        while len(outs) < N and not stopped:
            k = min(WAVE, N - len(outs)); reqs = [REQ] * (k // REQ) + ([k % REQ] if k % REQ else [])
            wo = []
            with cf.ThreadPoolExecutor(len(reqs)) as ex:
                for o, g in ex.map(go, reqs): wo += o; gen += g
            outs += wo; ne = [o for o in wo if o.strip()]; nonempty += ne
            if len(ne) < k // 2: raise RuntimeError(f"INFRA: only {len(ne)} of {k} prover outputs")
            wc = [B.extract(o, nm) for o in wo]; cands += wc
            new = [p for p in dict.fromkeys((p or "").strip() for p in wc) if p and p not in U]
            chunks = [new[i:i + CH] for i in range(0, len(new), CH)]
            with cf.ThreadPoolExecutor(max(1, len(chunks))) as ex:
                R_ = list(ex.map(lambda ch: B.check(dict(name=nm, stmt=st), c["ctx"], ch), chunks))
            for ch, res in zip(chunks, R_):
                if any(w.startswith("INFRA") for _, w in res): raise RuntimeError("INFRA: " + next(w for _, w in res if w.startswith("INFRA"))[:150])
                U.update(zip(ch, res))
            if STOP and any(U[p][0] for p in new): stopped = True
        uniq = [p for p in dict.fromkeys((p or "").strip() for p in cands) if p]
        okp = lambda p: p in U and (U[p][0] or U[p][1] == "not confirmed (enough passes)")
        good = sorted({p for p in U if U[p][0]}, key=len)
        npass = sum(okp((p or "").strip()) for p in cands)
        rec = dict(id=c["id"], tag=TAG, n=len(cands), n_nonempty=len(nonempty), n_unique=len(uniq), n_checked=len(U), npass=npass,
                   confirmed=len(good), stopped=stopped, proofs=good[:4], gen_tokens=gen, secs=round(time.time() - t0),
                   arms=servers, lean=B.S.REMOTE, fails=[(p[:800], U[p][1][:300]) for p in list(U)[:2] if not U[p][0]])
    except Exception as e:
        rec = dict(id=c["id"], tag=TAG, n=0, npass=0, infra=True, why=str(e)[:300], secs=round(time.time() - t0))
        try: os.remove(f"{CL}/" + hashlib.md5(c["id"].encode()).hexdigest())     # an infra failure can be retried by any process
        except OSError: pass
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"{TAG} {c['id'][-70:]}: {rec['npass']}/{rec['n']}" + (" (stopped)" if rec.get("stopped") else "") + f" uniq {rec.get('n_unique')} {rec['secs']}s" + (" INFRA " + rec.get("why", "")[:100] if rec.get("infra") else ""), flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 24)) as ex: list(ex.map(one, C))
print("SCREEN DONE", TAG, flush=True)
