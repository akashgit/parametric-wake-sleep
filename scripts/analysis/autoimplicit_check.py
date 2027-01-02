"""Statements behind lemma-level claims elaborated with autoImplicit OFF (1 Jan 2027, approved ~23:40; Lean only; ledger note in #55).
All our checks compile with plain `lake env lean`, where autoImplicit is ON (the grh project's lakefile turns it off): an unbound name in a
model-written statement is then silently bound as an implicit argument, so the statement differs from the one intended. Each statement is
compiled in its own check context twice, as written (control) and under `set_option autoImplicit false in` (and relaxedAutoImplicit false),
both with `sorry` proofs; a statement FAILS if the control elaborates and the autoImplicit-off copy has an error in its lines.
Scope, in order: the t40 lemma of ledger #36 (heckeAction_mul_norm_mul_eq_zero_step2_step1; runs/bp/hunt/A/cands.jsonl); the 21 open
lemmas E0 reached (any of the 9 arms, c > 0); the 53 held-out lemmas; the 11 lemmas of the frontier-alone check (#47,
runs/bp/rt/E0/opus_lemmas/items.json). Contexts: the hunt case's ctx, and E0's check context (boards.json) for the rest.
    LEAN_REMOTE=rhbuild.minic BP_SLOTS=20 python3 scripts/analysis/autoimplicit_check.py  -> runs/bp/autoimplicit_check.jsonl"""
import concurrent.futures as cf, json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
R = B.ROOT; OUT = os.path.join(R, "runs/bp/autoimplicit_check.jsonl")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
ARMS = ("base", "A", "A0", "As", "B", "C", "D", "E", "Aw")


def items():
    ID = ("con1|New/Congruences/FirstOrder/TiedTraces.lean::heckeAction_mul_norm_mul_eq_zero##heckeAction_mul_norm_mul_eq_zero_step2|"
          "heckeAction_mul_norm_mul_eq_zero_step2_step1")
    c = next(x for x in jl(os.path.join(R, "runs/bp/hunt/A/cands.jsonl")) if x["id"] == ID)
    out = [dict(group="t40 lemma of #36", tid=40, lemma=c["step"], stmt=c["stmt"], ctx=c["ctx"])]
    Bd = {int(k): v for k, v in json.load(open(os.path.join(R, "runs/bp/rt/E0/boards.json"))).items()}
    X = {(t, x["name"]): x for t, b in Bd.items() for x in b["lemmas"]}
    reached = sorted({(y["tid"], y["lemma"]) for y in jl(os.path.join(R, "runs/bp/rt/E0/attack.jsonl"))
                      if not y.get("infra") and y["arm"] in ARMS and y["status"] == "open" and y["c"] > 0})
    held = sorted((t, x["name"]) for t, b in Bd.items() if not b["setaside"] for x in b["lemmas"] if x["heldout"])
    opus = [(int(y["tid"]), y["lemma"]) for y in json.load(open(os.path.join(R, "runs/bp/rt/E0/opus_lemmas/items.json")))["items"]]
    for g, L in (("open lemma E0 reached", reached), ("held-out lemma", held), ("frontier-alone check (#47)", opus)):
        for k in L: out.append(dict(group=g, tid=k[0], lemma=k[1], stmt=X[k]["stmt"], ctx=X[k]["ctx"]))
    return out


def one(it):
    n = it["lemma"]; head = it["ctx"] + "\n\n"; stmt = re.sub(r"^\s*/--.*?-/\s*", "", it["stmt"], flags=re.S)   # doc comment dropped
    ren = lambda suf: re.sub(r"((?:theorem|lemma)\s+)" + re.escape(n) + r"(?![\w'.])", r"\g<1>" + n + suf, stmt, count=1)
    a = ren("_aiON") + " := by\n  sorry\n\n"
    b = "set_option autoImplicit false in\nset_option relaxedAutoImplicit false in\n" + ren("_aiOFF") + " := by\n  sorry\n"
    l0 = head.count("\n") + 1; l1 = l0 + a.count("\n"); l2 = l1 + b.count("\n")
    rc, o = B.lean(head + a + b)
    if o == "error: timeout" or o.startswith("error: ssh"): return dict(it, ctx=None, infra=True)
    errs = [(int(m.group(1)), m.group(0)) for m in re.finditer(r":(\d+):\d+: error[^\n]*(?:\n(?![^\n]*:\d+:\d+: )[^\n]*){0,2}", o)]
    pre = [e for l, e in errs if l < l0]; on = [e for l, e in errs if l0 <= l < l1]; off = [e for l, e in errs if l1 <= l < l2]
    st = "context error" if pre else "control fails" if on else "FAILS with autoImplicit off" if off else "ok"
    return dict(group=it["group"], tid=it["tid"], lemma=n, result=st, errors_off=[e[:300] for e in off], errors_on=[e[:300] for e in on],
                errors_before=[e[:200] for e in pre[:2]])


def main():
    its = items(); done = {(y["tid"], y["lemma"], y["group"]) for y in jl(OUT) if not y.get("infra")}
    todo = [x for x in its if (x["tid"], x["lemma"], x["group"]) not in done]
    print(f"{len(its)} statements ({', '.join(f'{g}: {sum(1 for x in its if x['group'] == g)}' for g in dict.fromkeys(x['group'] for x in its))}); {len(todo)} to run", flush=True)
    with cf.ThreadPoolExecutor(int(os.environ.get("BP_SLOTS", 20))) as ex:
        for r in ex.map(one, todo):
            with open(OUT, "a") as f: f.write(json.dumps(r) + "\n")
            print(f"{r['group'][:22]:22s} t{r['tid']:<2} {r['lemma'][-50:]:50s} {r.get('result', 'INFRA')} {(r.get('errors_off') or [''])[0][:120]}", flush=True)
    Y = {}
    for y in jl(OUT):
        if not y.get("infra"): Y[(y["tid"], y["lemma"], y["group"])] = y
    for g in dict.fromkeys(x["group"] for x in its):
        ys = [y for k, y in Y.items() if k[2] == g]
        print(f"{g}: {len(ys)} checked; " + ", ".join(f"{r}: {sum(1 for y in ys if y['result'] == r)}" for r in sorted({y['result'] for y in ys})))
    print("distinct statements failing:", sorted({(k[0], k[1]) for k, y in Y.items() if y["result"].startswith("FAILS")}))


if __name__ == "__main__":
    main()
