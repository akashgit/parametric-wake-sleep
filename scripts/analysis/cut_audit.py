"""Audit of character cuts in prompts (1 Jan 2027, after the E1 board cut was found). No model calls, no Lean.
For each prompt builder behind a reported result, measures on the real inputs how many characters were cut and from which part
(lemma list, file prefix, board plans, statement). A slice s[-N:] keeps the END, so the statement (always last) is never cut there;
what is lost is the front: first the lemma list (placed first), then the start of the file.
    python3 scripts/analysis/cut_audit.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], "report"]
import e1 as E1
F, B, T = E1.F, E1.B, E1.T


def front_cut(parts, N):
    """parts = [(label, text)] in prompt order; keep the last N chars. -> {label: chars lost}, whole-part losses."""
    tot = sum(len(t) for _, t in parts); lost = max(0, tot - N); out = {}
    for lab, t in parts:
        d = min(lost, len(t)); out[lab] = d; lost -= d
    return out


def summary(name, rows, labels):
    n = len(rows); print(f"\n== {name}: {n} prompts")
    for lab in labels:
        cut = [r[lab] for r in rows if r[lab] > 0]; full = [r for r in rows if r[lab] > 0 and r[lab] >= r[lab + '_len']]
        print(f"   {lab:10s}: cut in {len(cut)}/{n} (median lost {sorted(cut)[len(cut) // 2] if cut else 0} chars; removed entirely in {len(full)})")


# 1. the 38 theorems: Opus-alone prompt (B.opus_task: retries #39, fps retry arm #41, E1 (iii) #44) and the loop's coach prompt (#41, trip)
R1, R2, R3 = [], [], []
for tid, x in sorted(E1.ITEMS.items()):
    lib, tp, t, r = F.tinfo(x); st = t["stmt"] + " := by\n  sorry"
    Dd = F.run_data(x["run"]); wide = T.libtext(Dd["I"], Dd["fb"][x["key"]]["top"]) + "\n"; assert lib.startswith(wide); fl = lib[len(wide):]
    c = front_cut([("wide_list", wide), ("file_list", fl), ("prefix", tp), ("statement", "\n\n" + st)], 30000)
    R1.append(dict(tid=tid, **c, wide_list_len=len(wide), file_list_len=len(fl), prefix_len=len(tp), statement_len=len(st) + 2,
                   formEnd_ext_in_wide="formEnd_ext" in wide))
    # coach (fps.plan_code, e2.plan_code): lib[-3000:] + tp[-8000:]
    c2 = front_cut([("wide_list", wide), ("file_list", fl)], 3000)
    R2.append(dict(tid=tid, **c2, prefix=max(0, len(tp) - 8000), wide_list_len=len(wide), file_list_len=len(fl), prefix_len=len(tp)))
    # E1 look-again: lib[-8000:] + tp[-12000:] + render[-30000:]  (board measured separately: see e1 board numbers)
    R3.append(dict(tid=tid, list=max(0, len(lib) - 8000), prefix=max(0, len(tp) - 12000), list_len=len(lib), prefix_len=len(tp)))
summary("Opus alone on the 38 (opus_task, last 30,000 chars)", R1, ["wide_list", "file_list", "prefix", "statement"])
summary("Loop / trip coach prompt on the 38 (list last 3,000, prefix last 8,000; board uncut)", R2, ["wide_list", "file_list", "prefix"])
summary("E1 look-again on the 38 (list last 8,000, prefix last 12,000)", R3, ["list", "prefix"])

# 2. the very-hard screen (#40): 103 candidates, opus_task with both lists
import vh_screen as VH
R4 = []
for y in E1.jl(os.path.join(B.ROOT, "runs/bp/vh/screen.jsonl")):
    Dd = VH.run_data(y["run"]); t = Dd["TK"][y["key"]]; prefix, rlib = B.context(t, Dd["tasks"], Dd["order"])
    wide = T.libtext(Dd["I"], Dd["fb"][y["key"]]["top"]) + "\n"; st = t["stmt"] + " := by\n  sorry"
    c = front_cut([("wide_list", wide), ("file_list", rlib), ("prefix", prefix), ("statement", "\n\n" + st)], 30000)
    R4.append(dict(key=y["key"], ok=y.get("ok"), **c, wide_list_len=len(wide), file_list_len=len(rlib), prefix_len=len(prefix), statement_len=len(st) + 2))
summary("Very-hard screen #40 (opus_task, last 30,000 chars)", R4, ["wide_list", "file_list", "prefix", "statement"])
print("   wide list cut: solved", sum(1 for r in R4 if r["ok"] and r["wide_list"] > 0), "unsolved", sum(1 for r in R4 if not r["ok"] and r["wide_list"] > 0),
      "| wide list removed entirely: solved", sum(1 for r in R4 if r["ok"] and r["wide_list"] >= r["wide_list_len"]), "unsolved", sum(1 for r in R4 if not r["ok"] and r["wide_list"] >= r["wide_list_len"]))

# 3. S0 on FATE (#42): prefix + statement, last 30,000
import fate_s0 as S0
R5 = []
for x in S0.load_items():
    st = x["stmt"] + " := by\n  sorry"; c = front_cut([("prefix", x["prefix"]), ("statement", "\n\n" + st)], 30000)
    R5.append(dict(id=x["id"], **c, prefix_len=len(x["prefix"]), statement_len=len(st) + 2))
summary("S0 on FATE #42 (last 30,000 chars)", R5, ["prefix", "statement"])

# 4. prover window (bpteach.step_prompt / NOCOT: last 8,000 of list + context + statement) on E0's 607 open lemmas
import e0 as E0
R6 = []
for tid, b in E0.load_boards().items():
    lib = F.tinfo(E1.ITEMS[tid])[0] if tid in E1.ITEMS else ""
    for x in b["lemmas"]:
        if x["status"] != "open": continue
        st = x["stmt"] + " := by\n  sorry"; c = front_cut([("list", lib), ("context", x["ctx"]), ("statement", "\n\n" + st)], 8000)
        R6.append(dict(**c, list_len=len(lib), context_len=len(x["ctx"]), statement_len=len(st) + 2))
summary("Prover prompt on E0's open lemmas (last 8,000 chars)", R6, ["list", "context", "statement"])
print("\n38 with the wide list cut in opus_task:", [(r["tid"], r["wide_list"], r["wide_list_len"]) for r in R1 if r["wide_list"] > 0])
json.dump(dict(opus38=R1, coach38=R2, e1look=R3, vh=R4, s0=R5, prover_e0=R6), open(os.path.join(B.ROOT, "runs/bp/cut_audit.json"), "w"))
