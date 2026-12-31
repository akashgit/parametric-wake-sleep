"""Track B: compute every screening denominator from the raw files (no hand-entered numbers).
    python3 scripts/analysis/hunt_B_report.py  > runs/bp/hunt/B/report_numbers.txt
"""
import json, glob, collections, os, re
D = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/hunt/B")


def jl(pat):
    out = []
    for fn in sorted(glob.glob(f"{D}/{pat}")):
        for l in open(fn):
            try: out.append(json.loads(l))
            except ValueError: pass
    return out


def src_of(k): return k.split("/")[0]
P = {p["key"]: p for p in jl("problems.jsonl")}
print("== Pool (stage 0: compiles with sorry)")
c = collections.defaultdict(lambda: [0, 0, 0])
for p in P.values():
    s = p["src"].split("_")[0]; c[s][0] += 1; c[s][1] += p["ok"]; c[s][2] += bool(p.get("syntax_fix"))
for s, (n, ok, fx) in c.items(): print(f"  {s}: {n} statements, {ok} usable ({fx} with the ∑-in syntax fix), {n - ok} dropped")
drops = collections.Counter(re.sub(r":\d+:\d+", "", p["why"])[:70] for p in P.values() if not p["ok"])
print("  drop reasons:", drops.most_common(8))
AXK = set(json.load(open(f"{D}/prefix_axiom_keys.json")))
print(f"  NOTE: {len(AXK)} usable ProverBench problems declare `axiom`s in their header (earlier parts of multi-part problems); a proof of them cannot pass the strict audit (standard axioms only), so they are INELIGIBLE for criterion 4 (they were screened anyway).")


def agg(recs):
    n = collections.Counter(); k = collections.Counter(); kc = collections.Counter()
    for r in recs:
        if r.get("infra"): continue
        n[r["key"]] += r["n"]; k[r["key"]] += r["npass_batch"]; kc[r["key"]] += r["nconf"]
    return n, k, kc


base_recs = jl("base32_s*.jsonl") + jl("base96_s*.jsonl") + jl("lowtop_s*.jsonl") + jl("putnam32_s*.jsonl") + jl("fmath32.jsonl") + jl("lowtop_putnam.jsonl") + jl("fmath_base_top*.jsonl")
bn, bk, bkc = agg(base_recs)
print("\n== Untrained prover screen (DeepSeek-Prover-V2-7B as downloaded; NOCOT prompt; T=1.0)")
bysrc = collections.defaultdict(lambda: [0, 0, 0])
for x in bn:
    s = src_of(x); bysrc[s][0] += 1; bysrc[s][1] += bn[x]; bysrc[s][2] += bk[x] > 0
for s, (n, smp, sol) in sorted(bysrc.items()): print(f"  {s}: {n} problems, {smp} samples, solved {sol} ({sol / max(n, 1):.0%})")
assert all(bkc[x] > 0 for x in bn if bk[x] > 0), "a problem counted solved without a confirmed pass"

ei_recs = jl("ei1_64_s*.jsonl") + jl("fmath_ei1_32.jsonl")
en, ek, ekc = agg(ei_recs)
print("\n== Global practice: ei1 = untrained prover LoRA-trained on its own verified proofs (1,691 proofs of 443 solved problems)")
e1 = [x for x in en if not x.startswith("fmath/")]; e2 = [x for x in en if x.startswith("fmath/")]
print(f"  miniF2F/ProverBench/Putnam: sampled on {len(e1)} untrained-unsolved problems, {sum(en[x] for x in e1)} samples; solved {sum(1 for x in e1 if ek[x] > 0)}")
for x in sorted(e1):
    if ek[x] > 0: print(f"    {x}: ei1 {ek[x]}/{en[x]} vs untrained {bk[x]}/{bn[x]}")
print(f"  FormalMATH-Lite (all problems, 32 each, like the untrained screen): {len(e2)} problems, {sum(en[x] for x in e2)} samples; solved {sum(1 for x in e2 if ek[x] > 0)}; "
      f"untrained-only {sum(1 for x in e2 if bk[x] > 0 and ek[x] == 0)}, ei1-only {sum(1 for x in e2 if ek[x] > 0 and bk[x] == 0 and bn[x] > 0)}, both {sum(1 for x in e2 if ek[x] > 0 and bk[x] > 0)}")

big_b = agg(jl("bigbase_s*.jsonl")); big_e = agg(jl("bigei1_s*.jsonl"))
print("\n== Large-sample run (untrained vs ei1, same cap, stop at first pass) on Putnam unsolved-at-32 + chosen IMO")
print(f"  untrained: {len(big_b[0])} problems, {sum(big_b[0].values())} samples, solved {sum(1 for x in big_b[0] if big_b[1][x] > 0)}: {sorted(x for x in big_b[0] if big_b[1][x] > 0)}")
print(f"  ei1:       {len(big_e[0])} problems, {sum(big_e[0].values())} samples, solved {sum(1 for x in big_e[0] if big_e[1][x] > 0)}: {sorted(x for x in big_e[0] if big_e[1][x] > 0)}")

A = {}
for r in jl("opus_a8.jsonl"): A[r["key"]] = r
print("\n== Opus alone, 8 attempts with Lean feedback (stop at first success), high effort")
ok = [r for r in A.values() if r["ok"]]; fail = [r for r in A.values() if not r["ok"]]
print(f"  given {len(A)} problems; solved {len(ok)} (by attempt: {dict(sorted(collections.Counter(r['rounds'] for r in ok).items()))}); failed {len(fail)}")
print(f"  cost ${sum(r['cost'] for r in A.values()):.2f}; tokens {sum(r['tokens'] for r in A.values())} (output {sum(r['out_tokens'] for r in A.values())})")
bys = collections.defaultdict(lambda: [0, 0])
for r in A.values(): bys[src_of(r["key"])][0] += 1; bys[src_of(r["key"])][1] += r["ok"]
print("  by source (solved/given):", {s: f"{v[1]}/{v[0]}" for s, v in bys.items()})
false = {}
for fn in glob.glob(f"{D}/practice/*.json"):
    st = json.load(open(fn))
    if any(c.get("false") for c in st.get("coach", [])): false[st["key"]] = next(c["err"] for c in st["coach"] if c.get("false"))
print(f"  failures answered FALSE by the coach (mis-formalized): {sum(1 for r in fail if r['key'] in false)} of {len(fail)}")
for r in fail:
    print(f"    {r['key']}: {'FALSE: ' + false[r['key']][9:150].replace(chr(10), ' ') if r['key'] in false else 'NOT marked false'}")
inv = jl("invalid_extract/opus_a8.jsonl")
print(f"  (plus {len(inv)} earlier A8 records voided by the extractor bug and re-run: {[r['key'] for r in inv]})")

print("\n== Candidates for criterion 3 (trained solves, untrained 0 at >= the same count; or untrained <= 2/128) and their Opus A8 result")
for x in sorted(set(en) | set(bn) | set(big_e[0])):
    tr_k = ek[x] + big_e[1].get(x, 0); tr_n = en[x] + big_e[0].get(x, 0)
    un_k = bk[x] + big_b[1].get(x, 0); un_n = bn[x] + big_b[0].get(x, 0)
    if (tr_k > 0 and un_k == 0) or (1 <= un_k <= 2 and un_n >= 128) or (tr_k > 0 and un_k <= 2 and un_n >= 128):
        a = A.get(x)
        print(f"  {x}: trained {tr_k}/{tr_n}, untrained {un_k}/{un_n}; Opus A8: {('solved at attempt %d' % a['rounds']) if a and a['ok'] else ('FAILED' if a else 'not run')}")
AU = {}
for r in jl("audit_a8.jsonl"): AU[r["key"]] = r
if AU:
    elig = [r for k, r in AU.items() if k not in AXK]
    print(f"\n== Strict audit of Opus A8 proofs: {sum(r['ok'] for r in elig)}/{len(elig)} pass (excluding {len(AU) - len(elig)} axiom-header problems); failures: {[r['key'] for r in elig if not r['ok']]}")
UND = ["putnam/putnam_2026_d3", "putnam/putnam_1979_b5", "putnam/putnam_1995_a6", "putnam/putnam_2011_a6"]
print("\n== Opus A8 UNDETERMINED (infrastructure, killed 31 Dec 04:30; see PROGRESS 04:45): " + ", ".join(UND))
print("   zero completed Opus calls: every call asked for an MCP browser tool (denied) and the CLI's follow-up request hit the 900 s kill, or thought past 900 s")
print("\n== Opus spend by Track B tag")
L = [json.loads(l) for l in open(os.path.expanduser("~/frontier-math/wake-sleep/runs/opus_ledger.jsonl")) if '"hunt_B' in l]
t = collections.defaultdict(float)
for r in L: t[r["tag"]] += r["cost"]
print(" ", {k: round(v, 2) for k, v in t.items()}, "total $%.2f" % sum(t.values()))

# reconciliation with Claude Code's own session transcripts (bpwake.opus runs `claude -p` with cwd=/tmp)
try:
    import time as _t
    PR = dict(inp=4e-6, cw=5e-6, cr=0.2e-6, out=20e-6)          # fitted exactly (max rel. error 0.000) on the hunt_B ledger rows
    tot = 0.0
    for fn in glob.glob(os.path.expanduser("~/.claude/projects/-private-tmp/*.jsonl")):
        if os.path.getmtime(fn) < _t.time() - 86400 * 3: continue
        first = None; msgs = {}
        for l in open(fn, errors="replace"):
            try: r = json.loads(l)
            except ValueError: continue
            m = r.get("message") or {}
            if not isinstance(m, dict): continue
            if r.get("type") == "user" and first is None: c = m.get("content"); first = (c if isinstance(c, str) else json.dumps(c))[:200]
            if r.get("type") == "assistant" and m.get("usage"): msgs[m.get("id")] = m["usage"]
        if first and "competition-style" in first:
            tot += sum(u.get("input_tokens", 0) * PR["inp"] + u.get("cache_creation_input_tokens", 0) * PR["cw"] + u.get("cache_read_input_tokens", 0) * PR["cr"] + u.get("output_tokens", 0) * PR["out"] for u in msgs.values())
    print(f"  Track B A8 usage recorded in Claude Code transcripts: ${tot:.2f} vs ledger hunt_B_a8 ${t.get('hunt_B_a8', 0):.2f} -> unledgered ${tot - t.get('hunt_B_a8', 0):.2f}"
          " (plus requests killed mid-flight, not recorded anywhere; upper bound ~$34 at 116 output tok/s)")
except Exception as e: print("  transcript reconciliation failed:", repr(e)[:200])
