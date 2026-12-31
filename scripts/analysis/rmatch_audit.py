"""Strict audit of every retry success in rmatch (PREREG_R38.md M1) and vh_screen (M2): the proof recompiles after the REAL file prefix
with the original statement, no `sorry` warning, `#print axioms` lists only propext / Classical.choice / Quot.sound, no banned tokens.
Writes runs/bp/vh/audit.jsonl. Usage: LEAN_REMOTE=... python3 scripts/analysis/rmatch_audit.py"""
import json, os, re, sys, time
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpteach as T, bpwake as B
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
STD = {"propext", "Classical.choice", "Quot.sound"}; RUNS = {}


def run_data(run):
    if run not in RUNS:
        rd = os.path.join(B.ROOT, "runs/bp", run); tasks, order, I, fb, key, _ = T.load(rd); RUNS[run] = dict(TK={key(t): t for t in tasks})
    return RUNS[run]


def real_head(t):
    Bl = B.blocks(open(os.path.join(B.GRH_LOCAL, t["file"])).read()); real = "\n\n".join(Bl[:t["idx"]]); m = T.DOC_END.search(real)
    return (real[:m.start()] if m else real) + "\n\n"


def audit(t, proof):
    if B.S.BANNED.search(B.S.strip_comments(proof)): return ["banned token"]
    src = t["stmt"] + " :=" + proof.rstrip() + "\n"; head = real_head(t); first = head.count("\n") + 1
    name = re.search(r"(?:theorem|lemma)\s+(\S+)", t["stmt"]).group(1)
    for k in range(3):
        rc, o = B.lean(head + src + f"\n#print axioms {name}\n")
        if o.startswith("error:"): time.sleep(60); continue
        why = [e.group(0)[:200] for e in re.finditer(r":(\d+):\d+: error[^\n]*", o) if int(e.group(1)) >= first][:1]
        if re.search(r":(\d+):\d+: warning: declaration uses [`']sorry[`']", o): why.append("sorry warning")
        ax = re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", o)
        got = [set(a.strip() for a in a_.split(",") if a.strip()) for n_, a_ in ax if n_ == name or n_.endswith("." + name.split(".")[-1])]
        if not got: why.append("no axioms output")
        elif got[-1] - STD: why.append(f"axioms {sorted(got[-1] - STD)}")
        return why
    return ["INFRA: lean unavailable"]


done = {(y["src"], y["key"]) for y in jl(os.path.join(B.ROOT, "runs/bp/vh/audit.jsonl"))}
todo = []
TG = {x["tid"]: x for x in json.load(open(os.path.join(B.ROOT, "runs/bp/adapt2/main/definitive38.json")))}
for y in jl(os.path.join(B.ROOT, "runs/bp/adapt3/main/rmatch.jsonl")):
    if y.get("ok"): todo.append(("rmatch", TG[y["tid"]]["run"], TG[y["tid"]]["key"], y["proof"]))
for y in jl(os.path.join(B.ROOT, "runs/bp/vh/screen.jsonl")):
    if y.get("ok"): todo.append(("screen", y["run"], y["key"], y["proof"]))
for src, run, key, proof in todo:
    if (src, key) in done: continue
    t = run_data(run)["TK"][key]; why = audit(t, proof)
    rec = dict(src=src, run=run, key=key, name=t["name"], ok=not why, why=why)
    with open(os.path.join(B.ROOT, "runs/bp/vh/audit.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")
    print("AUDIT", src, t["name"][:45], "PASS" if not why else why, flush=True)
