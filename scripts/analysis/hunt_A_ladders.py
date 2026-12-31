"""Track A step 5 helper: for every clean-round candidate, the status of the other steps of its ladder (who proved each: trained /
untrained / retrieval arms, Opus step attempts; or via a fully proved sub-ladder), and whether the theorem already has a system proof
or an Opus-alone record (baseline 2 rounds, E2 opus_more, E8 beyond_opus).
    python3 scripts/analysis/hunt_A_ladders.py  -> runs/bp/hunt/A/ladders.json"""
import collections, json, os, sys
sys.path.insert(0, os.path.expanduser("~/frontier-math/wake-sleep/proofcomp/rh"))
import bpwake as B
A = os.path.join(B.ROOT, "runs/bp/hunt/A")
jl = lambda p: [json.loads(l) for l in open(p)] if os.path.exists(p) else []
C = [c for c in jl(f"{A}/cands.jsonl") if c["src"] == "clean"]
arm = lambda c: "trained" if c is not None and 1 <= c <= 99 else "untrained" if c is not None and (c == 0 or 101 <= c <= 199) else "retr" if c is not None and 201 <= c <= 299 else "other"
out = {}
for run in sorted({c["run"] for c in C}):
    rd = os.path.join(B.ROOT, "runs/bp", run); roots = {c["root"] for c in C if c["run"] == run}
    L = {r["key"]: r for r in jl(f"{rd}/teach.jsonl") if r.get("ok")}
    T2 = {(s["key"], s["step"]): s for s in jl(f"{rd}/teach2.jsonl") if s.get("ok")}
    who = collections.defaultdict(set)
    for l in open(f"{rd}/steps.jsonl"):
        x = json.loads(l)
        if x["ok"] and x["key"].split("##")[0] in roots: who[(x["key"], x["step"])].add(arm(x["cycle"]))
    for x in jl(f"{rd}/opus_steps.jsonl"):
        if x.get("ok") and x["key"] in roots: who[(x["key"], x["step"])].add("opus_" + str(x.get("src", "E6")))
    opus_thm = {}
    for f, tag in (("opus.jsonl", "A2"), ("opus_more.jsonl", "E2"), ("beyond_opus.jsonl", "E8")):
        for x in jl(f"{rd}/{f}"):
            if x["key"] in roots: opus_thm.setdefault(x["key"], []).append(dict(src=tag, ok=x.get("ok", x.get("more_ok")), rounds=x.get("rounds", x.get("more_rounds")), ladder_ok=x.get("ladder_ok")))
    sysp = {}
    for f in ("system.jsonl", "system_frozen.jsonl", "system_retr.jsonl"):
        for x in jl(f"{rd}/{f}"):
            if x.get("ok") and x["key"] in roots: sysp.setdefault(x["key"], []).append(f)
    for k in roots:
        st = []
        for nm, _ in L[k]["steps"]:
            w = sorted(who[(k, nm)]); s2 = T2.get((k, nm)); sub = None
            if s2: sub = {sn: sorted(who[(k + "##" + nm, sn)]) for sn, _ in s2["steps"]}
            st.append(dict(step=nm, who=w, sub=sub, sub_full=bool(sub) and all(sub.values())))
        out[f"{run}|{k}"] = dict(steps=st, missing=[s["step"] for s in st if not s["who"] and not s["sub_full"]], opus_thm=opus_thm.get(k, []), system=sysp.get(k, []))
json.dump(out, open(f"{A}/ladders.json", "w"), indent=1)
for c in C:
    o = out[f"{c['run']}|{c['root']}"]
    print(c["id"][-60:], "missing:", len(o["missing"]), "system:", o["system"], "opus_thm:", [(x["src"], x["ok"]) for x in o["opus_thm"]])
