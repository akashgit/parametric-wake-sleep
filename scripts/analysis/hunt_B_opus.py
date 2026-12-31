"""Track B, Opus alone (bar A8): `bpwake.opus_task(dict(name, stmt), prefix, "", 8)` (stops at the first success), high effort,
with the competition-problem brief from hunt_B_common. Opus sees the same header + informal statement + formal statement as
the prover (its prompt keeps the last 30,000 characters, the prover's the last 8,000; these problems are far shorter).

    OPUS_TAG=hunt_B_a8 python3 hunt_B_opus.py --keys FILE --out FILE [--rounds 8] [--par 8]
Record per problem: key, ok, rounds, use (per round: ctx tokens, output tokens, cost), tokens (sum ctx + out), cost, proof, att.
Resumable: keys already in --out are skipped.
"""
import concurrent.futures as cf, json, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B


def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


OUTF = arg("--out", ""); ROUNDS = arg("--rounds", 8); PAR = arg("--par", 8)
os.environ.setdefault("OPUS_EFFORT", "high")
P = {p["key"]: p for p in HC.load_problems()}
keys = [l.strip() for l in open(arg("--keys", "")) if l.strip() in P]
done = {json.loads(l)["key"] for l in open(OUTF)} if os.path.exists(OUTF) else set()
lock = threading.Lock()


def job(k):
    if os.path.exists(os.path.join(HC.OUT, "STOP_A8")): return      # graceful stop: in-flight problems finish, no new ones start
    p = P[k]
    t0 = time.time()
    r = B.opus_task(dict(name=p["name"], stmt=p["stmt"]), p["prefix"], "", ROUNDS)
    use = [u for u in r.get("use", []) if u]
    rec = dict(key=k, ok=r["ok"], rounds=r["rounds"], use=r.get("use"), tokens=sum(u["ctx"] + u["out"] for u in use),
               out_tokens=sum(u["out"] for u in use), cost=round(sum(u["cost"] for u in use), 4), proof=r.get("proof"),
               why=r.get("why", ""), att=r.get("att", []), secs=round(time.time() - t0), tag=os.environ.get("OPUS_TAG", ""))
    with lock, open(OUTF, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(time.strftime("%H:%M:%S"), k, "ok" if r["ok"] else "FAIL", r["rounds"], f"${rec['cost']:.2f}", flush=True)


if __name__ == "__main__":
    todo = [k for k in keys if k not in done]
    print(len(todo), "problems", flush=True)
    with cf.ThreadPoolExecutor(PAR) as ex:
        for f in [ex.submit(job, k) for k in todo]:
            try: f.result()
            except Exception as e: print("ERR", repr(e)[:300], flush=True)
    print("DONE", flush=True)
