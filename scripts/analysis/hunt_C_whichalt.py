"""Track C helper (Lean only, no Opus): which alternative of a top-level `first | a | b | ...` proof actually closes the goal
(Lean's `first` uses the first alternative that succeeds). Used to say which ARGUMENT the winning t28 proofs used.
  python3 hunt_C_whichalt.py   -> runs/bp/hunt/C/whichalt.jsonl"""
import concurrent.futures as cf, json, os, re, sys
sys.argv = [sys.argv[0], "dry_import_only"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("hc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt_C_selfcoach.py"))
hc = importlib.util.module_from_spec(spec); spec.loader.exec_module(hc)
B, T = hc.B, hc.T
OUT = hc.OUT


def variants(proof):
    """-> list of (alternative text, proof with only that alternative), for the first `first` at the top of the proof."""
    lines = proof.split("\n"); k = next(i for i, l in enumerate(lines) if l.strip() == "first")
    alts = []; ind = None
    for l in lines[k + 1:]:
        m = re.match(r"^(\s*)\| ", l)
        if m and (ind is None or len(m.group(1)) == ind): ind = len(m.group(1)); alts.append([l]); continue
        if alts: alts[-1].append(l)
    return [("\n".join(a), "\n".join(lines[:k + 1] + a)) for a in alts]


def probe(label, ctx, stmt, proof):
    vs = variants(proof)
    def run(v):
        head = ctx + "\n\n"; first = head.count("\n") + 1
        rc, o = B.lean(head + stmt + " :=" + v[1].rstrip() + "\n")
        errs = T.errors_after(o, first); sor = [m for m in re.finditer(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o) if int(m.group(1)) >= first]
        return not errs and not sor and not o.startswith("error:")
    with cf.ThreadPoolExecutor(8) as ex: ok = list(ex.map(run, vs))
    fired = next((i for i, o in enumerate(ok) if o), None)
    rec = dict(label=label, n_alts=len(vs), works=[i for i, o in enumerate(ok) if o], fired=fired, fired_text=vs[fired][0].strip()[:1500] if fired is not None else None)
    with open(f"{OUT}/whichalt.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")
    print(label, rec["works"], "FIRED:", rec["fired_text"], flush=True)


x = hc.t28(); lib, tp, t, r = hc.tinfo(x); L = dict(r["steps"])
jobs = []
for k in (1, 2, 3):                       # the winning r1_2 practice proof of each repeat, in its practice context
    hc.D = f"{OUT}/rep{k}"; tr = hc.tree(); tt = tr["28"]
    y = next(y for y in hc.jl(f"{hc.D}/res.jsonl") if y["item"] == "star_sqrtNegDInE_step2_r1_2" and y["proofs"])
    ctx = tp + "\n\n" + L["star_sqrtNegDInE_step1"] + " := by\n  sorry\n\n" + tt["nodes"]["star_sqrtNegDInE_step2_r1_1"]["stmt"] + " := by\n  sorry"
    jobs.append((f"rep{k} r1_2 (round {y['round']})", ctx, tt["nodes"]["star_sqrtNegDInE_step2_r1_2"]["stmt"], y["proofs"][0]))
s0 = next(y for y in hc.jl(f"{OUT}/step0.jsonl") if y["piece"] == "star_sqrtNegDInE_step2")
jobs.append(("step0 step2", tp + "\n\n" + L["star_sqrtNegDInE_step1"] + " := by\n  sorry", L["star_sqrtNegDInE_step2"], s0["proof"]))
hc.D = OUT
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: probe(*j), [j for j in jobs if "first" in j[3].split("\n")[1]]))
for j in jobs:
    if "first" not in j[3].split("\n")[1]: print(j[0], "no top-level `first` (single argument)")
