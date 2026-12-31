"""True Opus spend of every hunt tag (hunt_A*, hunt_B*, hunt_C*) since 30 Dec 23:30 EST (31 Dec 04:30Z): ledger vs Claude Code transcripts.

Why: bpwake.opus runs `claude -p` (cwd=/tmp) and writes a ledger line only when the call returns JSON. Calls killed at the timeout
(e.g. after a denied MCP tool request, the CLI's follow-up request runs into the 900 s kill) are billed but never ledgered.
Claude Code still writes each session's transcript to ~/.claude/projects/-private-tmp/<session>.jsonl, with the usage of every
COMPLETED API response.

Method:
 1. Sessions: every transcript in -private-tmp whose first record is at or after START - 20 min. Session usage = sum over its unique
    assistant message ids (a streamed response is written as several records with the same id and usage).
    Cost = usage * prices fitted by least squares on the hunt ledger rows (input $4/M, cache write $5/M, cache read $0.20/M,
    output $20/M; the fit is exact, max relative error printed).
 2. Matching: each ledger line (hunt tags, t >= START) is matched to the session with identical (output, cache-read, cache-write,
    input) token counts whose last record is within 30 min before the ledger time. Matched sessions carry the ledger's tag.
 3. Unmatched sessions (no ledger line = unledgered) get a tag by (a) the tag of matched sessions with the same prompt signature
    (first 120 characters of the prompt) and the same theorem name, else (b) the tag of the matched session with the same
    signature nearest in start time, else 'unknown'. Sessions outside the hunt tags are ignored (no hunt signature).
 4. In flight (recorded nowhere): an unmatched session whose last record is a request still waiting for a response (an
    `api-request` record, or a tool result) was killed while generating. Upper bound of what that request generated:
    (kill time - last record) seconds * 116 output tokens/s (the measured rate) * $20/M, where kill time = the earliest of start +
    timeout (900 s bpwake, 1,800 s hunt_B_a8r), a known manual kill, and the start of the next session on the same theorem with the
    same prompt (bpwake's retry). Sessions younger than their timeout are 'running' and not counted.

    python3 scripts/analysis/hunt_B_unledgered.py   -> runs/bp/hunt/unledgered.json (+ a printed table)
"""
import collections, datetime, glob, json, os, re, time
import numpy as np

ROOT = os.path.expanduser("~/frontier-math/wake-sleep")
START = "2026-12-31T04:30:00Z"
TD = os.path.expanduser("~/.claude/projects/-private-tmp")
OUT = os.path.join(ROOT, "runs/bp/hunt/unledgered.json")
def ts(s): return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
T0 = ts(START)

L = [json.loads(l) for l in open(os.path.join(ROOT, "runs/opus_ledger.jsonl"))]
L = [r for r in L if r["t"] >= START and r.get("tag", "").startswith("hunt_")]
CORR = [r for r in L if r.get("note") or (r["cost"] > 0 and r["out"] + r["cw"] + r["cr"] + r["inp"] == 0)]   # manual correction lines (no call behind them)
L = [r for r in L if r not in CORR]
X = np.array([[r["inp"], r["cw"], r["cr"], r["out"]] for r in L if r["cost"] > 0], float); y = np.array([r["cost"] for r in L if r["cost"] > 0])
coef = np.linalg.lstsq(X, y, rcond=None)[0]; maxrel = float(np.max(np.abs(X @ coef - y) / y))
PR = dict(inp=4e-6, cw=5e-6, cr=0.2e-6, out=20e-6)
def cost(u): return u["inp"] * PR["inp"] + u["cw"] * PR["cw"] + u["cr"] * PR["cr"] + u["out"] * PR["out"]

S = []
for fn in glob.glob(os.path.join(TD, "*.jsonl")):
    if os.path.getmtime(fn) < T0 - 1200: continue
    first = None; msgs = {}; t_first = t_last = None; last_kind = None
    for l in open(fn, errors="replace"):
        try: r = json.loads(l)
        except ValueError: continue
        tt = r.get("timestamp")
        if tt: t_first = t_first or tt; t_last = tt
        typ = r.get("type")
        if typ == "api-request": last_kind = "request"
        m = r.get("message") or {}
        if not isinstance(m, dict): continue
        c = m.get("content")
        if typ == "user":
            if first is None: first = c if isinstance(c, str) else json.dumps(c)
            elif isinstance(c, list) and c and c[-1].get("type") == "tool_result": last_kind = "tool_result"
        if typ == "assistant":
            last_kind = "response"
            if m.get("usage"): msgs[m.get("id")] = m["usage"]
    if not first or not t_first or ts(t_first) < T0 - 1200: continue
    u = dict(inp=sum(x.get("input_tokens", 0) for x in msgs.values()), cw=sum(x.get("cache_creation_input_tokens", 0) for x in msgs.values()),
             cr=sum(x.get("cache_read_input_tokens", 0) for x in msgs.values()), out=sum(x.get("output_tokens", 0) for x in msgs.values()))
    names = re.findall(r"(?:theorem|lemma)\s+([^\s(:{\[]+)", first.split("```lean4", 1)[-1])
    S.append(dict(fn=os.path.basename(fn), start=t_first, end=t_last, u=u, cost=cost(u), sig=re.sub(r"\s+", " ", first[:120]),
                  name=names[-1] if names else "", last=last_kind, tag=None))

# 2. match ledger lines to sessions
byu = collections.defaultdict(list)
for s in S: byu[(s["u"]["out"], s["u"]["cr"], s["u"]["cw"], s["u"]["inp"])].append(s)
nomatch = []
for r in L:
    cands = [s for s in byu.get((r["out"], r["cr"], r["cw"], r["inp"]), []) if s["tag"] is None and -60 <= ts(r["t"]) - ts(s["end"]) <= 1800]
    if cands: min(cands, key=lambda s: abs(ts(r["t"]) - ts(s["end"])))["tag"] = r["tag"]
    else: nomatch.append(r)

# 3. tag unmatched sessions
matched = [s for s in S if s["tag"]]
sig_tags = {s["sig"] for s in matched}
by_sig_name = collections.defaultdict(collections.Counter)
for s in matched: by_sig_name[(s["sig"], s["name"])][s["tag"]] += 1
un = [s for s in S if not s["tag"] and s["sig"] in sig_tags]
for s in un:
    c = by_sig_name.get((s["sig"], s["name"]))
    if c: s["utag"] = c.most_common(1)[0][0]; s["how"] = "signature+theorem"
    else:
        near = min((m for m in matched if m["sig"] == s["sig"]), key=lambda m: abs(ts(m["start"]) - ts(s["start"])))
        s["utag"] = near["tag"]; s["how"] = "signature+nearest time"

    # Track B's first A8 runs were all killed by 09:30:30Z; every later competition-style session is the approved re-run (hunt_B_a8r, 1,800 s)
    if s["utag"] == "hunt_B_a8" and s["start"] >= "2026-12-31T09:41:30Z": s["utag"] = "hunt_B_a8r"; s["how"] += " (re-run window)"

# 4. in flight
now = time.time()
KILLS = ["2026-12-31T05:43:00Z", "2026-12-31T09:30:25Z", "2026-12-31T10:14:06Z"]   # Track B manual kills: A8 batches 2-3 (00:43 EST); the 4 hung A8 problems; the 3 racing re-run attempts
for s in un:
    to = 1800 if s["utag"] == "hunt_B_a8r" else 900
    if now - ts(s["start"]) < to + 60: s["inflight_ub"] = 0.0; s["running"] = True; continue
    s["running"] = False
    # kill time = the earliest of: start + timeout; a known manual kill after the last record; the next session on the same theorem
    # with the same prompt signature (bpwake's retry starts right after the kill)
    kt = ts(s["start"]) + to
    for k in KILLS:
        if ts(s["end"]) <= ts(k) < kt: kt = ts(k)
    for o in S:
        if o is not s and o["sig"] == s["sig"] and o["name"] == s["name"] and ts(s["end"]) < ts(o["start"]) < kt: kt = ts(o["start"])
    s["inflight_ub"] = max(0.0, kt - ts(s["end"])) * 116 * 20e-6 if s["last"] in ("request", "tool_result") else 0.0

res = {}
for r in L:
    d = res.setdefault(r["tag"], dict(ledger_usd=0.0, ledger_calls=0, transcript_usd=0.0, unledgered_usd=0.0, unledgered_sessions=0, inflight_killed_ub_usd=0.0, running_sessions=0))
    d["ledger_usd"] += r["cost"]; d["ledger_calls"] += 1
for s in matched: res[s["tag"]]["transcript_usd"] += s["cost"]
for s in un:
    d = res.setdefault(s["utag"], dict(ledger_usd=0.0, ledger_calls=0, transcript_usd=0.0, unledgered_usd=0.0, unledgered_sessions=0, inflight_killed_ub_usd=0.0, running_sessions=0))
    if s["running"]: d["running_sessions"] += 1; continue
    d["transcript_usd"] += s["cost"]; d["unledgered_usd"] += s["cost"]; d["unledgered_sessions"] += 1; d["inflight_killed_ub_usd"] += s["inflight_ub"]
for d in res.values():
    for k in list(d): d[k] = round(d[k], 2) if isinstance(d[k], float) else d[k]
    d["true_usd_low"] = round(d["ledger_usd"] + d["unledgered_usd"], 2); d["true_usd_high"] = round(d["true_usd_low"] + d["inflight_killed_ub_usd"], 2)
tot = {k: round(sum(d[k] for d in res.values()), 2) for k in ["ledger_usd", "unledgered_usd", "inflight_killed_ub_usd", "true_usd_low", "true_usd_high"]}
out = dict(window_start=START, computed=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), method=__doc__.split("Method:")[1].split("python3")[0].strip(),
           price_fit=dict(per_million={k: round(v * 1e6, 3) for k, v in zip(["input", "cache_write", "cache_read", "output"], coef)}, max_rel_error=round(maxrel, 5)),
           sessions_in_window=len(S), ledger_lines=len(L), ledger_lines_without_transcript=len(nomatch),
           ledger_without_transcript_usd=round(sum(r["cost"] for r in nomatch), 2),
           matched_transcript_minus_ledger_usd=round(sum(s["cost"] for s in matched) - (sum(r["cost"] for r in L) - sum(r["cost"] for r in nomatch)), 2),
           unledgered_tagging=dict(collections.Counter(s["how"] for s in un)), tags=dict(sorted(res.items())), total=tot,
           corrections_already_in_ledger=[dict(t=r["t"], tag=r["tag"], cost=r["cost"], note=r.get("note", "")) for r in CORR],
           note_on_corrections="ledger_usd above counts real calls only; the correction lines are listed separately and must not be added on top of true_usd")
json.dump(out, open(OUT, "w"), indent=1)
print(f"price fit per M: {out['price_fit']['per_million']} (max rel err {maxrel:.5f}); sessions {len(S)}, ledger lines {len(L)}, ledger lines without a transcript {len(nomatch)} (${out['ledger_without_transcript_usd']})")
print(f"matched sessions: transcript - ledger = ${out['matched_transcript_minus_ledger_usd']} (should be ~0); unledgered tagged by {out['unledgered_tagging']}")
print(f"{'tag':22s} {'ledger':>8s} {'calls':>6s} {'unledg.':>8s} {'sess':>5s} {'inflight≤':>9s} {'true low':>9s} {'true high':>9s} running")
for k, d in sorted(res.items()):
    print(f"{k:22s} {d['ledger_usd']:8.2f} {d['ledger_calls']:6d} {d['unledgered_usd']:8.2f} {d['unledgered_sessions']:5d} {d['inflight_killed_ub_usd']:9.2f} {d['true_usd_low']:9.2f} {d['true_usd_high']:9.2f} {d['running_sessions']}")
print("TOTAL", tot)
for r in CORR: print("correction line already in the ledger (excluded above):", r["tag"], r["cost"], r["t"])
