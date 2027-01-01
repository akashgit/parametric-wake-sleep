"""Opus alone on lemmas only the trained prover proved (a check after E0; approved 1 Jan 2027, cap $12).
Items: open E0 lemmas (not held out) that a trained arm proved and the base prover never proved, over base + base2 + base3 rows of
runs/bp/rt/E0/attack*.jsonl (the rows present at the start; the list is frozen in ITEMS_F before any call), then the two extras.
Each lemma: 4 independent fresh Opus calls with the look-again context of E1 (the loop's final board, verified lemmas with proofs,
open ones with failed attempts; E1's LOOKAGAIN text) and one added line asking for move (C) on this lemma only. Each answer is
checked with E0's prover checker on the prover's own context (same verdict rule: compiles, no sorry, standard axioms only); a pass is
audited (banned tokens; the lemma compiled after the REAL file prefix with #print axioms).
Usage: OPUS_TAG=rt_opus_lemmas LEAN_REMOTE=rhbuild.minic BP_SLOTS=31 E0_LEAN_HOSTS_FILE=... python3 scripts/analysis/opus_lemmas.py run
       python3 scripts/analysis/opus_lemmas.py report"""
import concurrent.futures as cf, json, os, re, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MODE = sys.argv[1]; sys.argv = [sys.argv[0], "report"]
import e1 as E1
import e0 as E0
F, B, T = E1.F, E1.B, E1.T
OUT = os.path.join(B.ROOT, "runs/bp/rt/E0/opus_lemmas"); os.makedirs(OUT, exist_ok=True)
ITEMS_F, RES_F = f"{OUT}/items.json", f"{OUT}/res.jsonl"
CAP = 12.0; K = 4; lock = threading.Lock()
LISTED = {(2, "exists_conj_modKernel_leftPair_eq_p2_step1"), (18, "gridSpace_subdiag_p1_step3_r3_3"), (24, "pderiv_mem_multiSeriesRing_p2_step4"),
          (25, "map_differentIdeal_eq_span_sqrtNegDInE_route5_3"), (26, "exists_negLogTheta_frobenius_congruence_p1_step4_r2_1_r3_2_r4_1_r6_2_r7_1"),
          (26, "exists_negLogTheta_frobenius_congruence_p2_step3_r2_1_r3_2_r4_1_r6_2_r7_1"),
          (26, "exists_negLogTheta_frobenius_congruence_step5_r1_1_r3_2_r4_2_r6_2_r7_1"), (40, "heckeAction_mul_norm_mul_eq_zero_route6_3")}
EXTRA = [(19, "p2_step4_r2_1_r3_2_r5_1_r6_2"), (32, "step1_r2_1_r3_1_r4_2")]
ASK = ("\n\nIn this call, do only (C), and only for the OPEN lemma `{n}`: output a line `### LEMMA {n}` followed by exactly one ```lean4 "
       "code block containing the lemma with its statement unchanged and a complete proof.")


def freeze():
    rows = []
    for f in ("attack.jsonl", "attack_base2.jsonl", "attack_base3.jsonl"):
        rows += [y for y in E1.jl(f"{E0.OUT}/{f}") if not y.get("infra")]
    last = {(y["arm"], y["tid"], y["lemma"]): y for y in rows}
    base, tr = {}, {}
    for (a, t, n), y in last.items():
        if y["status"] != "open" or y.get("heldout"): continue
        if a in ("base", "base2", "base3"): b = base.setdefault((t, n), [0, 0]); b[0] += y["c"]; b[1] += y["n"]
        else: tr.setdefault((t, n), {})[a] = [y["c"], y["n"]]
    main = sorted(k for k, v in tr.items() if any(c > 0 for c, _ in v.values()) and base.get(k, [0, 0])[0] == 0)
    main = [k for k in main if (k[0], k[1]) in LISTED] + [k for k in main if (k[0], k[1]) not in LISTED]   # the 8 named in the request first
    extra = [k for t, frag in EXTRA for k in tr if k[0] == t and k[1].endswith(frag)]
    I = [dict(tid=t, lemma=n, base=base.get((t, n)), trained=tr[(t, n)], extra=(t, n) in extra) for t, n in main + extra]
    json.dump(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), base2_rows=sum(y["arm"] == "base2" for y in rows),
                   base3_rows=sum(y["arm"] == "base3" for y in rows), items=I), open(ITEMS_F, "w"), indent=1)
    return I


def spent():
    return sum(u["cost"] for u in E1.jl(B.OPUS_LEDGER) if u.get("tag") == os.environ.get("OPUS_TAG")) if os.path.exists(B.OPUS_LEDGER) else 0.0


def prompt_for(it):
    th = E1.board(it["tid"]); lib, tp, t, r = F.tinfo(th.x); RS = th.resolve(); head, kept = E1.verified_head(th, RS)
    assert it["lemma"] not in RS, "lemma is not open on the loop's board"
    return (E1.LOOKAGAIN.replace("{thm}", T.short(t["name"])) + ASK.format(n=it["lemma"]) + "\n\n```lean4\n" + lib[-8000:] + tp[-12000:] + "\n\n" +
            E1.render(th, RS, kept)[-30000:] + "\n```")


def one(it, k, prompt, x):
    if spent() >= CAP: return dict(tid=it["tid"], lemma=it["lemma"], k=k, capped=True)
    B._ouse.all = []; o = B.opus(prompt) or ""; us = list(B._ouse.all); n = it["lemma"]
    m = re.search(r"###\s*LEMMA[^\n]*\n(.*?)(?=###|\Z)", o, re.S); blk = m.group(1) if m else o
    p = B.extract(blk, n) or B.extract(o, n)
    rec = dict(tid=it["tid"], lemma=n, k=k, usd=round(sum(u["cost"] for u in us), 4), tokens=sum(u["ctx"] + u["out"] for u in us),
               has_proof=p is not None, answer=o[-6000:])
    if p is None: rec.update(ok=False, why="no proof of the lemma in the answer"); return rec
    r = E0.check(n, x["stmt"], x["ctx"], [p])[0]
    rec.update(ok=bool(r and r[0]), why=(r[1] if r else "lean unavailable"), proof=p)
    if rec["ok"]:
        why = ["banned token"] if B.S.BANNED.search(B.S.strip_comments(p)) else F.compile_check(F.real_head(E1.ITEMS[it["tid"]]), x["stmt"] + " :=" + p.rstrip() + "\n", [n])
        rec.update(audit=why, ok=not why)
    return rec


def run():
    I = json.load(open(ITEMS_F))["items"] if os.path.exists(ITEMS_F) else freeze()
    Bd = E0.load_boards(); done = {(y["tid"], y["lemma"], y["k"]) for y in E1.jl(RES_F) if not y.get("capped")}
    print(f"{len(I)} lemmas; tag spent ${spent():.2f} of ${CAP}", flush=True)
    for j in range(0, len(I), 2):                       # two lemmas at a time, all 4 calls each (complete sets in priority order)
        jobs = []
        for it in I[j:j + 2]:
            x = next(x for x in Bd[it["tid"]]["lemmas"] if x["name"] == it["lemma"]); pr = prompt_for(it)
            jobs += [(it, k, pr, x) for k in range(1, K + 1) if (it["tid"], it["lemma"], k) not in done]
        with cf.ThreadPoolExecutor(8) as ex:
            for rec in ex.map(lambda a: one(*a), jobs):
                with lock, open(RES_F, "a") as f: f.write(json.dumps(rec) + "\n")
                print(f"t{rec['tid']} {rec['lemma'][-40:]} call {rec['k']}: " + ("CAPPED" if rec.get("capped") else f"{'PASS' if rec['ok'] else 'fail'} ${rec['usd']:.2f} {rec.get('why', '')[:80]}"), flush=True)
        if spent() >= CAP: print("cap reached", flush=True); break


def report():
    meta = json.load(open(ITEMS_F)); R = [y for y in E1.jl(RES_F) if not y.get("capped")]
    print(f"frozen {meta['t']} (base2 rows {meta['base2_rows']}, base3 rows {meta['base3_rows']})")
    for it in meta["items"]:
        rs = [y for y in R if y["tid"] == it["tid"] and y["lemma"] == it["lemma"]]
        tr = ", ".join(f"{a} {c}/{n}" for a, (c, n) in it["trained"].items() if c > 0)
        print(f"t{it['tid']:2d} {it['lemma'][-44:]:44s} Opus {sum(y['ok'] for y in rs)}/{len(rs)} ${sum(y['usd'] for y in rs):.2f} | base {it['base'][0]}/{it['base'][1]} | "
              f"trained {tr}{' (extra)' if it['extra'] else ''}")
    print(f"total ${sum(y['usd'] for y in R):.2f}, {len(R)} calls")


if __name__ == "__main__":
    {"run": run, "report": report, "freeze": lambda: print(json.dumps(freeze(), indent=0)[:3000])}[MODE]()
