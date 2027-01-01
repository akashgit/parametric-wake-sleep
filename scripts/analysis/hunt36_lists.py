"""Re-check of ledger #36 under #40's rule (approved 1 Jan 2027, cap $10, tag hunt36_lists): Opus on the t40 sub-step lemma
heckeAction_mul_norm_mul_eq_zero_step2_step1 with BOTH lemma lists (library-wide + file) and otherwise the same prompt as #36's
sessions (B.opus_task: OPUS_BRIEF + list + check context + statement, up to 4 attempts with Lean's feedback, same history format),
but WITHOUT opus_task's cut to the last 30,000 characters (with the cut, the list would be dropped entirely). 2 fresh sessions.
Records whether formEnd_ext (used by every passing proof in #36) is in the list Opus sees. A pass is checked by B.check (as in #36)
and then by hunt_A_strict.py (real file prefix, banned tokens, #print axioms).
    OPUS_TAG=hunt36_lists LEAN_REMOTE=... python3 scripts/analysis/hunt36_lists.py
  -> runs/bp/hunt/A/opus_lists36.jsonl"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A"); OUT = f"{A}/opus_lists36.jsonl"; CAP = 10.0; SESSIONS = 2; ROUNDS = 4
assert os.environ.get("OPUS_TAG") == "hunt36_lists"
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
ID = ("con1|New/Congruences/FirstOrder/TiedTraces.lean::heckeAction_mul_norm_mul_eq_zero##heckeAction_mul_norm_mul_eq_zero_step2|"
      "heckeAction_mul_norm_mul_eq_zero_step2_step1")
c = next(x for x in jl(f"{A}/cands.jsonl") if x["id"] == ID)


def spent():
    return sum(u.get("cost", 0) for u in jl(B.OPUS_LEDGER) if u.get("tag") == "hunt36_lists")


def lists():
    rd = os.path.join(B.ROOT, "runs/bp", c["run"]); tasks, order, I, fb, key, _ = T.load(rd); t = {key(x): x for x in tasks}[c["root"]]
    tp, rlib = T.context(t, tasks, order); wide = T.libtext(I, fb[c["root"]]["top"])
    return wide, rlib


def session(t, prefix, lib):
    """B.opus_task without the [-30000:] cut."""
    code = lib + prefix + "\n\n" + t["stmt"] + " := by\n  sorry"
    prompt = B.OPUS_BRIEF + "\n\n```lean4\n" + code + "\n```"; hist = []; att = []; use = []; err = ""
    for r in range(ROUNDS):
        if spent() >= CAP: return dict(ok=False, why="capped", rounds=r, att=att, use=use, prompt_chars=len(prompt))
        B._ouse.last = None; out = B.opus(prompt + "".join(hist)); use.append(B._ouse.last)
        p = B.extract(out, t["name"]); ok, err = B.check(t, prefix, [p])[0]
        if ok: return dict(ok=True, proof=p, rounds=r + 1, att=att, use=use, prompt_chars=len(prompt))
        if err.startswith("INFRA"): return dict(ok=False, why=err, rounds=r + 1, att=att, use=use, prompt_chars=len(prompt), infra=True)
        att.append(dict(proof=p, err=(err or "no proof found")[:3000], answer_tail=(out or "")[-1500:]))
        hist.append(f"\n\nYour previous attempt:\n```lean4\n{t['stmt']} :={(p or '').rstrip()}\n```\nLean reported:\n{err or 'no proof found in your answer'}\nFix it.")
    return dict(ok=False, why=err[:400], rounds=ROUNDS, att=att, use=use, prompt_chars=len(prompt))


def main():
    wide, rlib = lists(); lib = wide + "\n" + rlib
    info = dict(wide_list_chars=len(wide.strip()), file_list_chars=len(rlib), context_chars=len(c["ctx"]),
                formEnd_ext_in_wide="formEnd_ext" in wide, formEnd_ext_in_file="formEnd_ext" in rlib, formEnd_ext_in_context="formEnd_ext" in c["ctx"])
    print(info, flush=True)
    done = [y for y in jl(OUT) if not y.get("infra") and y.get("why") != "capped"]
    for s in range(len(done) + 1, SESSIONS + 1):
        r = session(dict(name=c["step"], stmt=c["stmt"]), c["ctx"], lib); u = [x for x in r["use"] if x]
        rec = dict(id=ID, session=s, **info, ok=r["ok"], rounds=r["rounds"], proof=r.get("proof"), why=r.get("why", ""), infra=r.get("infra", False),
                   prompt_chars=r["prompt_chars"], att=r["att"], cost=round(sum(x["cost"] for x in u), 4), ctx_tokens=sum(x["ctx"] for x in u),
                   out_tokens=sum(x["out"] for x in u))
        if r["ok"]:
            pf = f"{A}/lists36_pass_{s}.jsonl"; open(pf, "w").write(json.dumps(dict(id=ID, proof=r["proof"], who="opus_lists36")) + "\n")
            rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt_A_strict.py"), "--proofs", pf,
                                 "--out", f"{A}/strict_lists36.jsonl"], capture_output=True, text=True)
            rec["strict"] = (jl(f"{A}/strict_lists36.jsonl") or [{}])[-1]; rec["strict_rc"] = rc.returncode
        with open(OUT, "a") as f: f.write(json.dumps(rec) + "\n")
        print(f"session {s}: {'PASS at attempt ' + str(r['rounds']) if r['ok'] else 'fail x' + str(r['rounds'])} ${rec['cost']:.2f} {rec['why'][:100]}"
              + (f" strict={rec.get('strict')}" if r["ok"] else ""), flush=True)
    print(f"hunt36_lists spent ${spent():.2f}", flush=True)


if __name__ == "__main__":
    main()
