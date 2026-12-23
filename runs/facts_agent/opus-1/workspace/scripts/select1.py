"""SELECTION: turn raw wake traces into training targets using ONLY agreement among the model's own outputs.
 - forward facts: majority vote over (phrasings x doc orderings x latent/CoT)
 - reversal: keep the model's own reversal answers X for mentor Y only if forward-consensus mentor(X) == Y (cycle consistency)
 - two-hop: keep the model's own CoT answers only if they agree with the chain of its forward-consensus one-hop answers
All targets are verbatim model outputs (or the answer line of a verbatim model CoT). Gold is used ONLY to print diagnostics."""
import os, sys, json, re, collections, random
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *
IN = sys.argv[1] if len(sys.argv) > 1 else "wake1.jsonl"; OUT = sys.argv[2] if len(sys.argv) > 2 else "sel1.json"
rows = [json.loads(l) for l in open(IN)]
# ---------------- gold (diagnostics only) ----------------
P = {p["name"]: p for p in W["world"]["people"]}; C = {c["name"]: c for c in W["world"]["cities"]}
MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
def gold(rel, s):
    if rel == "country": return C[s]["country"]
    if rel in ("city", "prof", "mentor"): return P[s][rel]
    if rel == "rev": return MENTEE[s]
    if rel == "mentor_city": return P[P[s]["mentor"]]["city"]
    if rel == "mentor_prof": return P[P[s]["mentor"]]["prof"]
    if rel == "city_country": return C[P[s]["city"]]["country"]
# ---------------- collect answers ----------------
def ans_of(r, text):
    if r["mode"] == "cot":
        if "Answer:" not in text: return None
        return extract(r["rel"], final_part("cot", text), r["subj"])
    return extract(r["rel"], final_part("latent", text), r["subj"])
votes = collections.defaultdict(collections.Counter)
for r in rows:
    r["ans"] = [ans_of(r, t) for t in r["outs"]]
    for a in r["ans"]:
        if a: votes[(r["rel"], r["subj"])][a] += 1
FWD = {}
for rel in ["city", "prof", "mentor", "country"]:
    ok = []; margins = []
    for s in SUBJ[rel]:
        v = votes[(rel, s)]; top = v.most_common(2)
        FWD[(rel, s)] = top[0][0] if top else None
        tot = sum(v.values()); margins.append(top[0][1] / tot if top else 0)
        ok.append(FWD[(rel, s)] == gold(rel, s))
    print(f"forward consensus {rel:8s} acc={sum(ok)/len(ok):.3f}  mean top-share={sum(margins)/len(margins):.2f}")
# per-source accuracy (diagnostic)
src = collections.defaultdict(list)
for r in rows:
    for a in r["ans"]: src[(r["rel"], r["mode"], r["hint"], r["samp"])].append(a == gold(r["rel"], r["subj"]))
print("per-sample teacher accuracy by (rel, mode, hint, sampling):")
for k in sorted(src): print("   ", k, round(sum(src[k]) / len(src[k]), 3), len(src[k]))
def chain(rel, s):
    if rel == "mentor_city": m = FWD[("mentor", s)]; return FWD.get(("city", m)), m
    if rel == "mentor_prof": m = FWD[("mentor", s)]; return FWD.get(("prof", m)), m
    if rel == "city_country": c = FWD[("city", s)]; return FWD.get(("country", c)), c
SELECT = {}
for rel in ["rev", "mentor_city", "mentor_prof", "city_country"]:
    cov = 0; prec = []; maj = []; chain_ok = []
    for s in SUBJ[rel]:
        v = votes[(rel, s)]
        maj.append(bool(v) and v.most_common(1)[0][0] == gold(rel, s))
        if rel == "rev":
            cons = [(a, n) for a, n in v.most_common() if FWD.get(("mentor", a)) == s]
        else:
            ch, _ = chain(rel, s); chain_ok.append(ch == gold(rel, s))
            cons = [(a, n) for a, n in v.most_common() if a == ch]
        if cons:
            SELECT[(rel, s)] = cons[0][0]; cov += 1; prec.append(cons[0][0] == gold(rel, s))
    print(f"{rel:13s} plain-majority acc={sum(maj)/len(maj):.3f}  consistent-coverage={cov/len(SUBJ[rel]):.3f}  precision={sum(prec)/max(1,len(prec)):.3f}"
          + (f"  chain-of-consensus acc={sum(chain_ok)/len(chain_ok):.3f}" if chain_ok else ""))
for k, v in FWD.items(): SELECT[k] = v
# ---------------- build training targets (verbatim model text) ----------------
def clean_ans(t):
    t = t.strip().strip("*").strip(); t = re.sub(r"\*\*", "", t); return t.rstrip(".").strip()
def bridge(rel, s):
    return chain(rel, s)[1] if rel in ("mentor_city", "mentor_prof", "city_country") else None
EX = []
by = collections.defaultdict(list)
for r in rows: by[(r["rel"], r["subj"], r["mode"])].append(r)
stats = collections.Counter()
for (rel, s, mode), rs in by.items():
    tgt = SELECT.get((rel, s))
    if tgt is None: stats[f"drop_noselect/{rel}"] += 1; continue
    br = bridge(rel, s)
    for ti in range(len(TQ[rel])):
        q = TQ[rel][ti].format(n=s)
        if mode == "latent":
            # verbatim latent output for this exact question if any ordering produced the selected answer
            cands = [t for r in rs if r["t"] == ti for t, a in zip(r["outs"], r["ans"]) if a == tgt]
            if not cands:   # answer line of a consistent CoT trace for the same (rel, subj)  (System-2 -> System-1)
                cands = [clean_ans(final_part("cot", t)) for r in by[(rel, s, "cot")] for t, a in zip(r["outs"], r["ans"]) if a == tgt]
                cands = [c for c in cands if extract(rel, c, s) == tgt and len(c) < 80]
                stats[f"latent_from_cot/{rel}"] += bool(cands)
            if not cands:
                cands = [t for r in rs for t, a in zip(r["outs"], r["ans"]) if a == tgt]
            if cands:
                t = collections.Counter(c.strip() for c in cands).most_common(1)[0][0]
                EX.append({"kind": "latent", "rel": rel, "subj": s, "q": q, "user": q + SUF["latent"], "resp": t, "tgt": tgt, "gold_ok": tgt == gold(rel, s)})
                stats[f"latent/{rel}"] += 1
        else:
            pool = [(t, r) for r in rs for t, a in zip(r["outs"], r["ans"]) if a == tgt and "Answer:" in t]
            if br: pool = [(t, r) for t, r in pool if br.lower() in t.lower()]
            pool = [(t, r) for t, r in pool if "hint" not in t.lower()]
            same = [(t, r) for t, r in pool if r["t"] == ti and not r["hint"]]
            use = same or pool
            if not use: stats[f"drop_cot/{rel}"] += 1; continue
            use.sort(key=lambda x: len(x[0]))
            t = use[0][0] if len(use) < 3 else random.Random(hash((rel, s, ti)) % 1000).choice(use[: max(1, len(use) // 2)])[0]
            EX.append({"kind": "cot", "rel": rel, "subj": s, "q": q, "user": q + SUF["cot"], "resp": t.strip(), "tgt": tgt, "gold_ok": tgt == gold(rel, s),
                       "borrowed": not same})
            stats[f"cot/{rel}"] += 1
print(dict(sorted(stats.items())))
g = collections.defaultdict(list)
for e in EX: g[(e["kind"], e["rel"])].append(e["gold_ok"])
print("selected-target precision vs gold (diagnostic):")
for k in sorted(g): print("   ", k, len(g[k]), round(sum(g[k]) / len(g[k]), 3))
json.dump({"examples": EX, "select": {f"{k[0]}|{k[1]}": v for k, v in SELECT.items()}}, open(OUT, "w"))
random.seed(1)
for e in random.sample([e for e in EX if e["kind"] == "cot" and e["rel"] in ("rev", "mentor_city")], 3): print("----", e["user"], "\n", e["resp"][:700])
for e in random.sample([e for e in EX if e["kind"] == "latent" and e["rel"] in ("rev", "mentor_city", "city_country")], 6): print("----", e["user"], "=>", e["resp"])
