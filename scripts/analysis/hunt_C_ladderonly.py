"""Track C post-hoc check (Lean only, no Opus): does Opus + the INITIAL ladder (no coaching) give an audited proof of t28?
Pieces: step1 and step3 = Opus's round-0 practice proofs (rep1), step2 = Step 0's direct Opus proof (8-attempt conversation).
Writes runs/bp/hunt/C/ladderonly.json."""
import json, os, sys
sys.argv = [sys.argv[0], "import_only"]
import importlib.util
spec = importlib.util.spec_from_file_location("hc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt_C_selfcoach.py"))
hc = importlib.util.module_from_spec(spec); spec.loader.exec_module(hc)
x = hc.t28(); lib, tp, t, r = hc.tinfo(x); L = dict(r["steps"]); OUT = hc.OUT
r0 = {k: [y for y in hc.jl(f"{OUT}/rep{k}/res.jsonl") if y["round"] == 0] for k in (1, 2, 3)}
use0 = {k: {y["item"]: hc.usum(y["use"]) for y in v} for k, v in r0.items()}
pf = {y["item"]: y["proofs"][0] for y in r0[1] if y["proofs"]}
s0 = next(y for y in hc.jl(f"{OUT}/step0.jsonl") if y["piece"] == "star_sqrtNegDInE_step2"); pf["star_sqrtNegDInE_step2"] = s0["proof"]
src = "\n" + "".join(L[s] + " :=" + pf[s].rstrip() + "\n\n" for s in x["steps"]) + t["stmt"] + " :=" + r["assembly"].rstrip() + "\n"
hc.D = OUT; tr = {}; hc.ttree(tr, 28)
why = hc.audit(x, tr, dict(src=src, via="ladder"))
tok = s0["tot"]["tot"] + use0[1]["star_sqrtNegDInE_step1"]["tot"] + use0[1]["star_sqrtNegDInE_step3"]["tot"]
cost = s0["tot"]["cost"] + use0[1]["star_sqrtNegDInE_step1"]["cost"] + use0[1]["star_sqrtNegDInE_step3"]["cost"]
rec = dict(audit_ok=not why, why=why, tokens=tok, cost=round(cost, 2), round0_use=use0, src=src)
json.dump(rec, open(f"{OUT}/ladderonly.json", "w"), indent=1)
print("audit", "ok" if not why else why, "| tokens", tok, "$", round(cost, 2))
for k, v in use0.items(): print(k, {i.replace("star_sqrtNegDInE", ""): (u["tot"], u["cost"]) for i, u in v.items()})
