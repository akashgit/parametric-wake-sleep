#!/usr/bin/env python3
"""Opus spend since the budget start (runs/opus_budget.json).        python3 opus_spend.py
  experiments: the exact ledger written by bpwake.opus (Claude Code's total_cost_usd per call), by tag and effort;
  chat:        this project's interactive sessions, priced from their transcripts (Opus 5.5 list prices, cache write = 1.25 x input)."""
import collections, glob, json, os
R = os.path.expanduser("~/frontier-math/wake-sleep/runs")
b = json.load(open(f"{R}/opus_budget.json")); since = b["since"]
tag, eff, n = collections.Counter(), collections.Counter(), collections.Counter()
for l in open(f"{R}/opus_ledger.jsonl") if os.path.exists(f"{R}/opus_ledger.jsonl") else []:
    r = json.loads(l)
    if r["t"] >= since: tag[r["tag"]] += r["cost"]; eff[r["effort"]] += r["cost"]; n[r["tag"]] += 1
P = dict(input_tokens=4, output_tokens=20, cache_creation_input_tokens=5, cache_read_input_tokens=0.2)   # $ per M tokens
chat = 0.0
for f in glob.glob(os.path.expanduser("~/.claude/projects/-Users-akasriva-frontier-math*/**/*.jsonl"), recursive=True):
    seen = set()
    for l in open(f, errors="replace"):
        try: r = json.loads(l)
        except ValueError: continue
        m = r.get("message") or {}; u = m.get("usage")
        if r.get("type") != "assistant" or not u or r.get("timestamp", "") < since or m.get("id") in seen: continue
        seen.add(m.get("id")); chat += sum((u.get(k) or 0) * p for k, p in P.items()) / 1e6
exp = sum(tag.values())
print(f"since {since}: experiments ${exp:.2f} of ${b['cap_usd']} cap   chat ${chat:.2f}   total ${exp + chat:.2f}")
for k, v in tag.most_common(): print(f"  {k:40s} {n[k]:5d} calls  ${v:8.2f}  (${v / n[k]:.2f}/call)")
if eff: print("  by effort:", {k: round(v, 2) for k, v in eff.items()})
