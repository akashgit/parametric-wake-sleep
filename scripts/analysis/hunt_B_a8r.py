"""Track B: A8 RE-RUN on the 4 Putnam problems whose first A8 run produced no Opus answer at all (MCP-tool hangs, 31 Dec 04:30).
Same protocol as bpwake.opus_task (same brief, same prompt, same history format "Your previous attempt ... Lean reported ... Fix it.",
stop at the first success, up to 8 attempts, high effort), with three differences, all approved by the orchestrator (04:41):
  * no MCP servers (`--strict-mcp-config`), so no tool requests can hang;
  * one `claude -p` call per attempt with a 1,800 s timeout (bpwake: two tries of 900 s);
  * a TRUE-spend guard shared by all problems: a new call starts only if spent + RES * (calls in flight + 1) <= CAP, where `spent` counts every
    completed call's billed cost and every call killed at the timeout at its upper bound (1,800 s * 116 output tok/s * $20/M + input).
    A problem stopped by the guard is recorded as budget-stopped (A8 still undetermined), never as an Opus failure.

    OPUS_TAG=hunt_B_a8r python3 hunt_B_a8r.py --keys FILE [--cap 25] [--res 2.5]  -> runs/bp/hunt/B/opus_a8r.jsonl
"""
import concurrent.futures as cf, json, os, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunt_B_common as HC
B = HC.B


def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


CAP = arg("--cap", 25.0); RES = arg("--res", 2.5); TIMEOUT = 1800; ROUNDS = 8
OUTF = os.path.join(HC.OUT, arg("--out", "opus_a8r.jsonl"))
P = {p["key"]: p for p in HC.load_problems()}
keys = [l.strip() for l in open(arg("--keys", "")) if l.strip() in P]
lock = threading.Lock(); S = dict(spent=0.0, inflight=0)
EFFORT = os.environ.get("OPUS_EFFORT", "high")


def call(prompt):
    """one claude -p call. -> (text or '', usage dict, cost counted, status)"""
    cmd = ["claude", "-p", prompt, "--model", "opus", "--tools", "", "--strict-mcp-config", "--output-format", "json", "--effort", EFFORT]
    t0 = time.time()
    try: r = subprocess.run(cmd, capture_output=True, text=True, cwd="/tmp", stdin=subprocess.DEVNULL, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        ub = TIMEOUT * 116 * 20e-6 + 0.3
        return "", dict(ctx=0, out=0, cost=None, secs=round(time.time() - t0)), ub, "timeout"
    try: j = json.loads(r.stdout)
    except ValueError: j = {}
    u = j.get("usage") or {}
    rec = dict(t=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), cost=j.get("total_cost_usd", 0), effort=EFFORT, out=u.get("output_tokens", 0),
               cw=u.get("cache_creation_input_tokens", 0), cr=u.get("cache_read_input_tokens", 0), inp=u.get("input_tokens", 0), tag=os.environ.get("OPUS_TAG", "hunt_B_a8r"))
    if j:
        with B._olock, open(B.OPUS_LEDGER, "a") as f: f.write(json.dumps(rec) + "\n")
    use = dict(ctx=rec["inp"] + rec["cw"] + rec["cr"], out=rec["out"], cost=round(rec["cost"] or 0, 4), secs=round(time.time() - t0))
    ok = r.returncode == 0 and not j.get("is_error") and (j.get("result") or "").strip()
    return (j["result"] if ok else ""), use, (rec["cost"] or 0), ("ok" if ok else f"error rc={r.returncode} {r.stderr[-200:]}")


def job(k):
    p = P[k]; t = dict(name=p["name"], stmt=p["stmt"])
    code = p["prefix"] + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code[-30000:] + "\n```"
    hist, att, use = [], [], []; t0 = time.time(); res = None
    for rnd in range(ROUNDS):
        with lock:
            if S["spent"] + RES * (S["inflight"] + 1) > CAP:
                res = dict(ok=False, budget_stop=True, rounds=rnd); break
            S["inflight"] += 1
        try: out, u, c, status = call(prompt + "".join(hist))
        finally:
            with lock: S["inflight"] -= 1
        with lock: S["spent"] += c
        u["status"] = status; use.append(u)
        print(time.strftime("%H:%M:%S"), k, f"attempt {rnd + 1}", status, f"${c:.2f}", f"spent ${S['spent']:.2f}", flush=True)
        p_ = B.extract(out, t["name"]) if out else None
        ok, err = B.check(t, p["prefix"], [p_])[0] if p_ else (False, "no proof found in your answer" if out else f"no answer ({status})")
        if ok: res = dict(ok=True, proof=p_, rounds=rnd + 1); break
        if err.startswith("INFRA"): res = dict(ok=False, infra=err, rounds=rnd + 1); break
        att.append(dict(proof=p_, err=(err or "no proof found")[:3000]))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p_ or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    if res is None: res = dict(ok=False, rounds=ROUNDS)
    rec = dict(key=k, **res, use=use, tokens=sum(x["ctx"] + x["out"] for x in use), out_tokens=sum(x["out"] for x in use),
               cost_billed=round(sum(x["cost"] or 0 for x in use), 4), cost_true_ub=round(sum((x["cost"] if x["cost"] is not None else TIMEOUT * 116 * 20e-6 + 0.3) for x in use), 4),
               att=att, secs=round(time.time() - t0), tag=os.environ.get("OPUS_TAG", ""), timeout=TIMEOUT, mcp=False)
    with lock, open(OUTF, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(time.strftime("%H:%M:%S"), k, "SOLVED" if res["ok"] else ("BUDGET-STOP" if res.get("budget_stop") else "FAIL"), res["rounds"], f"${rec['cost_true_ub']:.2f}", flush=True)


if __name__ == "__main__":
    done = {json.loads(l)["key"] for l in open(OUTF)} if os.path.exists(OUTF) else set()
    todo = [k for k in keys if k not in done]
    print(len(todo), "problems; cap $%.2f" % CAP, flush=True)
    with cf.ThreadPoolExecutor(len(todo) or 1) as ex:
        for f in [ex.submit(job, k) for k in todo]:
            try: f.result()
            except Exception as e: print("ERR", repr(e)[:300], flush=True)
    print("DONE spent $%.2f" % S["spent"], flush=True)
