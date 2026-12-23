import json, sys, random, collections, os
os.chdir(os.path.expanduser("~/wsp/fagent"))
name = os.environ.get("EV", "c3")
R = json.load(open(f"ev_{name}.json")); rows = R["rows"]; random.seed(0)
W = json.load(open("world.json")); P = {p["name"]: p for p in W["world"]["people"]}; MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
# per-template accuracy
acc = collections.defaultdict(list)
for r in rows:
    if r["mode"] != "gsm": acc[(r["mode"], r["type"], r["q"].replace(r["q"].split(" ")[-1], "")[:0] or r.get("rel"))].append(r["correct"])
tmpl = collections.defaultdict(list)
import re
for r in rows:
    if r["mode"] == "gsm": continue
    t = r["q"]
    for n in list(P) + [c["name"] for c in W["world"]["cities"]]: t = t.replace(n, "{n}")
    tmpl[(r["mode"], t)].append(r["correct"])
for k in sorted(tmpl):
    v = tmpl[k]
    if sum(v) / len(v) < 0.99: print(k, round(sum(v) / len(v), 3), len(v))
def show(mode, typ, rel=None, k=5):
    sel = [r for r in rows if r["mode"] == mode and r.get("type") == typ and not r["correct"] and (rel is None or r["rel"] == rel)]
    print("=" * 10, mode, typ, rel, len(sel))
    for r in random.sample(sel, min(k, len(sel))):
        extra = ""
        n = None
        for p in P:
            if p in r["q"]: n = p
        if n and rel == "mentor": extra = f" [mentee of subj: {MENTEE[n]}]"
        print("Q:", r["q"], "| gold:", r["a"], extra); print("OUT:", r["out"][-500:].replace("\n", " / ")); print("-")
for spec in os.environ.get("SHOW", "latent:twohop:mentor_prof,cot:direct:country,cot:twohop:city_country").split(","):
    m_, t_, r_ = spec.split(":"); show(m_, t_, r_ if r_ != "None" else None, 5)
g = [r for r in rows if r["mode"] == "gsm"]
for r in random.sample([r for r in g if not r["correct"]], 3): print("GSM gold", r["a"], "pred", r["pred"], "|", r["out"][-400:].replace("\n", " / "))
S = json.load(open("sel2.json")); print(collections.Counter((e["kind"], e["rel"]) for e in S["examples"]))
