"""Track A Opus screen (criterion 1/2 at the step level): Opus alone, up to 8 attempts with Lean feedback (bpwake.opus_task, stops at the
first success), with the SAME context the prover saw: lib (the lemma list) + check context (file prefix + earlier pieces as facts) +
the statement; Opus keeps the last 30,000 characters (the prover the last 8,000).
Only on candidates that passed the untrained screen (0 passes in N fresh samples, every distinct candidate checked).
    OPUS_TAG=hunt_A_opus8 python3 scripts/analysis/hunt_A_opus.py STAGE --screen base256 [--follow LOG] [--par 6] [--max-usd 70]
        [--rounds 8] [--ids FILE]
  --follow LOG: keep polling screen_base256.jsonl for new survivors until LOG contains "SCREEN DONE" and the queue is empty.
  --max-usd: stop starting new items once the ledger's hunt_A_* total passes this.
  -> runs/bp/hunt/A/opus_STAGE.jsonl"""
import concurrent.futures as cf, json, os, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); STAGE = sys.argv[1]; OUT = f"{A}/opus_{STAGE}.jsonl"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
C = {c["id"]: c for c in jl(f"{A}/cands.jsonl")}
MAXUSD, ROUNDS, FOLLOW = B.arg("--max-usd", 70.0), B.arg("--rounds", 8), B.arg("--follow", "")
assert os.environ.get("OPUS_TAG", "").startswith("hunt_A_"), "set OPUS_TAG=hunt_A_<stage>"
lock = threading.Lock(); started = set()


def spent():
    tot = 0.0
    for l in open(B.OPUS_LEDGER):
        try: r = json.loads(l)
        except ValueError: continue
        if str(r.get("tag", "")).startswith("hunt_A_"): tot += r.get("cost", 0)
    return tot


def queue():
    done = {y["id"] for y in jl(OUT) if not y.get("infra")}
    if B.arg("--ids", ""): ids = [l.strip() for l in open(B.arg("--ids", "")) if l.strip()]
    else: ids = [y["id"] for y in jl(f"{A}/screen_{B.arg('--screen', 'base256')}.jsonl") if not y.get("infra") and y["npass"] == 0 and y["n_checked"] == y["n_unique"]]
    return [i for i in ids if i not in done and i not in started]


def one(i):
    c = C[i]; t0 = time.time()
    if spent() > MAXUSD: print("BUDGET: hunt_A spend above", MAXUSD, "- skipping", i, flush=True); return
    try: r = B.opus_task(dict(name=c["step"], stmt=c["stmt"]), c["ctx"], c["lib"], ROUNDS)
    except Exception as e: r = dict(ok=False, why=f"INFRA EXC {e}", rounds=0, use=[])
    use = [u for u in r.get("use", []) if u]
    rec = dict(id=i, stage=STAGE, ok=bool(r.get("ok")), rounds=r.get("rounds"), proof=r.get("proof"), why=str(r.get("why", ""))[:400],
               infra=str(r.get("why", "")).startswith("INFRA"), use=r.get("use"), ctx_tokens=sum(u["ctx"] for u in use),
               out_tokens=sum(u["out"] for u in use), cost=round(sum(u["cost"] for u in use), 4), att=r.get("att"), secs=round(time.time() - t0),
               opus_prompt_chars=len((c["lib"] + c["ctx"] + "\n\n" + c["stmt"] + " := by\n  sorry")[-30000:]))
    with lock:
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"opus {STAGE} {i[-70:]}: {'OK at round ' + str(rec['rounds']) if rec['ok'] else 'FAIL x' + str(rec['rounds'])} ${rec['cost']:.2f}"
              + (" INFRA " + rec["why"][:100] if rec["infra"] else ""), flush=True)


with cf.ThreadPoolExecutor(B.arg("--par", 6)) as ex:
    futs = []
    while True:
        q = queue()
        for i in q: started.add(i); futs.append(ex.submit(one, i))
        if not FOLLOW: break
        if all("SCREEN DONE" in open(f).read() for f in FOLLOW.split(",")) and not queue(): break
        if spent() > MAXUSD: print("BUDGET reached; not queueing more", flush=True); break
        time.sleep(60)
    for f in futs: f.result()
print("OPUS DONE", STAGE, f"hunt_A spend ${spent():.2f}", flush=True)
