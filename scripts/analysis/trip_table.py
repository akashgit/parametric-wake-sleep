import sys, os, json, re, collections
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/scripts/analysis")); sys.argv = ["x", "report"]
import e1 as E1
F = E1.F; uses = F.uses
D = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp/e2/trip/T")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
TIDS = [0, 2, 4, 14, 17, 18, 19, 20, 24, 26, 32, 40, 47]
coach = jl(f"{D}/coach.jsonl"); status = {y["tid"]: y for y in jl(f"{D}/status.jsonl") if y.get("final")}
solved = {y["tid"]: y for y in jl(f"{D}/solved.jsonl") if y.get("audit_ok")}
out = {}
for tid in TIDS:
    th0 = E1.board(tid); RS0 = th0.resolve()                       # the loop's board
    D0 = F.D; F.D = os.path.dirname(D); th = F.Theorem("T", E1.ITEMS[tid]); F.D = D0
    assert th.A.rstrip("/").endswith("e2/trip/T"), th.A
    RS = th.resolve()
    carried = {n for n, ys in th.REC.items() for y in ys if y.get("carried") == "e0"}
    trained = sorted(n for n in carried if n not in RS0)           # open on the loop's board, proved by a trained E0 arm
    trained_on = [n for n in trained if n in RS]
    trip_plans = [p for p in th.plans() if p.get("round", 0) >= 20 or p["id"] == "e1"]
    used_plans = [(p["id"], [n for n in trained if n in p["deps"] or uses(n, p["asm"])]) for p in trip_plans]
    used_plans = [(i, u) for i, u in used_plans if u]
    used_asm = sorted({n for m, ents in th.tt["asm"].items() for a in ents if a.get("round", 0) >= 20 for n in trained if n in a["deps"]})
    # FINISH / ROUTE sections that mention a trained lemma
    fin = set()
    for f in os.listdir(f"{D}/answers"):
        m = re.match(r"c(\d+)_(\d+)\.txt", f)
        if not m or int(m.group(2)) != tid: continue
        txt = open(f"{D}/answers/{f}").read()
        for sec in re.findall(r"###\s*(?:FINISH|ROUTE)[^\n]*\n(.*?)(?=###|\Z)", txt, re.S):
            fin |= {n for n in trained if uses(n, sec)}
    # nearest plan by open leaves of its full closure
    def deepest(n, seen):
        if n in seen: return []
        seen.add(n)
        if n in RS: return []
        if n in th.pend: return [m for d in th.pend[n] for m in deepest(d, seen)]
        ent = th.tt["asm"].get(n, [])
        if not ent: return [n]
        unres = [d for d in ent[-1]["deps"] if d not in RS]
        return [n] if not unres else [m for d in unres for m in deepest(d, seen)]
    best = None
    for p in th.plans():
        L = []
        for s in p["deps"]:
            for m in deepest(s, set()):
                if m not in L: L.append(m)
        if best is None or len(L) < len(best[1]): best = (p["id"], L, p)
    # what Opus did with each open leaf, over all trip looks
    did = collections.defaultdict(list)
    for y in coach:
        if y["tid"] != tid: continue
        for n in best[1]:
            if n in y.get("items", []):
                v = y["results"].get(n)
                k = v.get("kind") if v else "no answer"
                if k == "failed":
                    txt = open(f"{D}/answers/c{y['round']}_{tid}.txt").read() if os.path.exists(f"{D}/answers/c{y['round']}_{tid}.txt") else ""
                    sec = re.search(r"###\s*ITEM\s+`?" + re.escape(F.T.short(n) if hasattr(F, 'T') else n) + r"`?[^\n]*\n(.*?)(?=###|\Z)", txt, re.S)
                    if not sec: sec = re.search(r"###\s*ITEM\s+`?" + re.escape(n) + r"`?[^\n]*\n(.*?)(?=###|\Z)", txt, re.S)
                    k = "failed split" if sec and len(re.findall(r"(?m)^\s*(?:lemma|theorem)\s+\S+", sec.group(1))) > 1 else "failed proof"
                did[n].append(f"r{y['round']}:{k}")
    refuted = th.tt.get("refuted", {})
    fin_t47 = None
    if tid in solved:
        src = solved[tid]["src"]; fin_t47 = [n for n in trained if uses(n, src)]
    out[tid] = dict(trained=trained, trained_proved_on_board=trained_on, used_in_trip_plans=used_plans, used_in_trip_asm=used_asm, in_finish_or_route_text=sorted(fin),
                    nearest=best[0], nearest_kind=best[2]["kind"], nearest_round=best[2].get("round"), open_leaves=best[1],
                    trained_in_nearest_closure=[n for n in trained if n in best[2]["deps"] or any(uses(n, a.get("proof", "")) for m in best[1] for a in th.tt["asm"].get(m, []))],
                    opus_did={n: did.get(n, ["never a work item"]) for n in best[1]}, refuted=[n for n in best[1] if n in refuted],
                    stop=status.get(tid, {}).get("stop", "running"), spent=status.get(tid, {}).get("spent", {}).get("cost"), solved=tid in solved, in_final_proof=fin_t47)
json.dump(out, open("/tmp/tripq/trip_table.json", "w"), indent=1)
for tid, o in out.items():
    print(f"\n### t{tid} [{o['stop']}, ${o['spent']}] solved={o['solved']}")
    print("  trained lemmas (open on loop board, proved by trained arm):", len(o["trained"]), [n[-28:] for n in o["trained"]])
    print("  used in trip plans:", o["used_in_trip_plans"], "| in trip assemblies:", [n[-28:] for n in o["used_in_trip_asm"]], "| named in FINISH/ROUTE text:", [n[-28:] for n in o["in_finish_or_route_text"]])
    print(f"  nearest plan {o['nearest']} ({o['nearest_kind']}, round {o['nearest_round']}): {len(o['open_leaves'])} open; trained in its closure: {[n[-28:] for n in o['trained_in_nearest_closure']]}")
    for n, d in o["opus_did"].items(): print("     open", n[-45:], "->", d, "REFUTED" if n in o["refuted"] else "")
    if o["in_final_proof"] is not None: print("  trained lemmas in the final proof:", o["in_final_proof"])
