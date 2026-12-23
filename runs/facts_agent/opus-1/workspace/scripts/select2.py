"""SELECTION v2. Training targets are chosen from the model's OWN doc-in-context outputs, using agreement among those outputs only.
 forward consensus  : majority over chat-cloze completions (8 doc orderings) -- the source with the highest self-agreement --
                      ties broken by QA votes.
 reversal           : model's reversal answers kept iff forward-consensus mentor(answer) == asked mentor (cycle consistency)
 two-hop            : model's two-hop CoT answers kept iff equal to the chain of its forward-consensus one-hop answers
 CoT traces         : additionally every factual claim in the trace ('A was mentored by B', 'A was born in C', 'A works as a P',
                      'C is a city in K') must agree with the forward consensus (claim check).
Gold is used ONLY for printed diagnostics."""
import os, sys, json, re, collections, random
os.chdir(os.path.expanduser("~/wsp/fagent")); sys.path.insert(0, ".")
from common import *
OUT = sys.argv[1] if len(sys.argv) > 1 else "sel2.json"
rows = [json.loads(l) for f in ["wake1.jsonl", "wake2.jsonl", "wake3.jsonl", "wake4.jsonl"] if os.path.exists(f) for l in open(f)]
P = {p["name"]: p for p in W["world"]["people"]}; C = {c["name"]: c for c in W["world"]["cities"]}
MENTEE = {p["mentor"]: p["name"] for p in W["world"]["people"]}
def gold(rel, s):
    if rel == "country": return C[s]["country"]
    if rel in ("city", "prof", "mentor"): return P[s][rel]
    if rel == "rev": return MENTEE[s]
    if rel == "mentor_city": return P[P[s]["mentor"]]["city"]
    if rel == "mentor_prof": return P[P[s]["mentor"]]["prof"]
    if rel == "city_country": return C[P[s]["city"]]["country"]
def ans_of(r, text):
    if r["mode"] == "cloze_raw": return None
    if r["mode"] == "cloze_chat": return extract(r["rel"], text, r["subj"])
    if r["mode"] == "cot":
        if "Answer:" not in text: return None
        return extract(r["rel"], final_part("cot", text), r["subj"])
    return extract(r["rel"], final_part("latent", text), r["subj"])
qa_votes = collections.defaultdict(collections.Counter); cz_votes = collections.defaultdict(collections.Counter)
for r in rows:
    r["ans"] = [ans_of(r, t) for t in r["outs"]]
    for a in r["ans"]:
        if a: (cz_votes if r["mode"] == "cloze_chat" else qa_votes)[(r["rel"], r["subj"])][a] += 1
def share(v): return v.most_common(1)[0][1] / sum(v.values()) if v else 0
for rel in ["city", "prof", "mentor", "country"]:
    print(f"self-agreement (mean top-share)  {rel:8s} cloze={sum(share(cz_votes[(rel, s)]) for s in SUBJ[rel]) / len(SUBJ[rel]):.2f}"
          f"  QA={sum(share(qa_votes[(rel, s)]) for s in SUBJ[rel]) / len(SUBJ[rel]):.2f}")
FWD = {}
for rel in ["city", "prof", "mentor", "country"]:
    ok = []
    for s in SUBJ[rel]:
        cz, qa = cz_votes[(rel, s)], qa_votes[(rel, s)]
        cands = set(cz) | set(qa)
        FWD[(rel, s)] = max(cands, key=lambda a: (cz[a], qa[a])) if cands else None
        ok.append(FWD[(rel, s)] == gold(rel, s))
    print(f"forward consensus {rel:8s} acc={sum(ok)/len(ok):.3f}")
def chain(rel, s):
    if rel == "mentor_city": m = FWD[("mentor", s)]; return FWD.get(("city", m)), [m]
    if rel == "mentor_prof": m = FWD[("mentor", s)]; return FWD.get(("prof", m)), [m]
    if rel == "city_country": c = FWD[("city", s)]; return FWD.get(("country", c)), [c]
SELECT = dict(FWD)
for rel in ["rev", "mentor_city", "mentor_prof", "city_country"]:
    cov = 0; prec = []
    for s in SUBJ[rel]:
        v = qa_votes[(rel, s)]
        cons = [(a, n) for a, n in v.most_common() if (FWD.get(("mentor", a)) == s if rel == "rev" else a == chain(rel, s)[0])]
        if cons: SELECT[(rel, s)] = cons[0][0]; cov += 1; prec.append(cons[0][0] == gold(rel, s))
    print(f"{rel:13s} consistent-coverage={cov/len(SUBJ[rel]):.3f}  precision={sum(prec)/max(1,len(prec)):.3f}")
# ---------- claim checker ----------
_alt = lambda L: "|".join(re.escape(x) for x in sorted(L, key=len, reverse=True))
PN, CN, KN, PR = _alt(PEOPLE), _alt(CITIES), _alt(COUNTRIES), _alt(PROFS)
PL = _alt(CITIES + COUNTRIES)
CLAIMS = [("mentor", re.compile(rf"({PN})\W+(?:was|is)\s+mentored\s+by\W+({PN})")),
          ("city", re.compile(rf"({PN})\W+(?:was|is)\s+born\s+in\W+(?:the\s+(?:city|country)\s+of\s+)?({PL})")),
          ("prof", re.compile(rf"({PN})\W+works\s+as\s+an?\W+({PR})")),
          ("country", re.compile(rf"({PL})\W+is\s+(?:a\s+city\s+)?(?:located\s+)?in\W+(?:the\s+(?:city|country)\s+of\s+)?({PL})")),
          ("mentor_inv", re.compile(rf"({PN})\W+mentored\W+({PN})"))]
def _valid(rel, a, b):
    if rel == "mentor_inv": return FWD.get(("mentor", b)) == a
    if rel == "city" and b in COUNTRIES: return FWD.get(("country", FWD.get(("city", a)))) == b   # 'born in <country>' must be the chain
    if rel == "country": return a in CITIES and b in COUNTRIES and FWD.get(("country", a)) == b    # countries are not cities
    return FWD.get((rel, a)) == b
def claims_ok(t):
    n = 0
    for rel, rx in CLAIMS:
        for a, b in rx.findall(t):
            if not _valid(rel, a, b): return False, n
            n += 1
    return True, n
def claim_set(t):
    S = set()
    for rel, rx in CLAIMS:
        for a, b in rx.findall(t):
            S.add(("mentor", b, a) if rel == "mentor_inv" else (rel, a, b))
    return S
def support(rel, s, tgt, t):
    """how many of the supporting facts (in the correct direction) the trace states; penalise distracting claims"""
    cs = claim_set(t)
    if rel == "rev": return 2 * (("mentor", tgt, s) in cs) - any(c[0] == "mentor" and c[1] == s for c in cs)
    if rel in ("city", "prof", "mentor", "country"): return int((rel, s, tgt) in cs)
    if rel in ("mentor_city", "mentor_prof"):
        m = FWD[("mentor", s)]; return int(("mentor", s, m) in cs) + int((rel.split("_")[1], m, tgt) in cs)
    if rel == "city_country":
        c = FWD[("city", s)]; return int(("city", s, c) in cs) + int(("country", c, tgt) in cs)
    return 0
def clean_ans(t):
    t = re.sub(r"\*\*", "", t.strip()).strip().strip("*").strip(); return t.rstrip(".").strip()
EX = []; by = collections.defaultdict(list)
for r in rows:
    if r["mode"] in ("latent", "cot"): by[(r["rel"], r["subj"], r["mode"])].append(r)
stats = collections.Counter(); rejected_claims = collections.Counter()
for (rel, s, mode), rs in sorted(by.items()):
    tgt = SELECT.get((rel, s))
    if tgt is None: stats[f"drop_noselect/{rel}"] += 1; continue
    br = chain(rel, s)[1] if rel in ("mentor_city", "mentor_prof", "city_country") else []
    # CoT pool for this (rel, subj)
    cpool = []
    for r in by[(rel, s, "cot")]:
        for t, a in zip(r["outs"], r["ans"]):
            if a != tgt or "Answer:" not in t or "hint" in t.lower() or "quote" in t.lower(): continue
            if any(b.lower() not in t.lower() for b in br): continue
            ok, n = claims_ok(t)
            if not ok: rejected_claims[rel] += 1; continue
            cpool.append((t.strip(), r, support(rel, s, tgt, t)))
    for ti in range(len(TQ[rel])):
        q = TQ[rel][ti].format(n=s)
        if mode == "latent":
            bare = lambda cs: [c for c in cs if len(c) <= 2 * len(tgt) + 8]
            cands = [t.strip() for r in rs if r["t"] == ti for t, a in zip(r["outs"], r["ans"]) if a == tgt]
            src = "same"
            if not bare(cands):
                cands = [t.strip() for r in rs for t, a in zip(r["outs"], r["ans"]) if a == tgt]; src = "other_template"
            if not bare(cands):   # System-2 -> System-1: the answer line of a consistent CoT of the model
                c2 = [clean_ans(final_part("cot", t)) for t, r, n in cpool]; c2 = [c for c in c2 if extract(rel, c, s) == tgt and len(c) < 60]
                if bare(c2): cands = c2; src = "from_cot"
            if not cands: stats[f"drop_latent/{rel}"] += 1; continue
            cnt = collections.Counter(cands)
            t = min(cnt, key=lambda c: (len(c) > 2 * len(tgt) + 8, -cnt[c], len(c)))   # prefer short/bare, then frequent
            EX.append({"kind": "latent", "rel": rel, "subj": s, "q": q, "user": q + SUF["latent"], "resp": t, "tgt": tgt, "src": src, "gold_ok": tgt == gold(rel, s)})
            stats[f"latent_{src}/{rel}"] += 1
        else:
            same = [x for x in cpool if x[1]["t"] == ti and not x[1].get("hint")]
            use = same or cpool
            if not use: stats[f"drop_cot/{rel}"] += 1; continue
            best = max(x[2] for x in cpool)
            if max(x[2] for x in use) < best: use = [x for x in cpool if x[2] == best]   # borrow a better-supported trace
            use = sorted(use, key=lambda x: (-x[2], len(x[0])))   # correct-direction support first, then shorter
            stats[f"cot_support{use[0][2]}/{rel}"] += 1
            use = [x for x in use if x[2] == use[0][2]]
            t = random.Random(f"{rel}{s}{ti}").choice(use[: max(1, min(3, len(use)))])[0]
            EX.append({"kind": "cot", "rel": rel, "subj": s, "q": q, "user": q + SUF["cot"], "resp": t, "tgt": tgt, "src": "same" if same else "borrowed", "gold_ok": tgt == gold(rel, s)})
            stats[f"cot_{'same' if same else 'borrowed'}/{rel}"] += 1
# cloze outputs (model's doc-phrased statements) as extra latent-style statements
CL = []
for r in rows:
    if r["mode"] == "cloze_chat" and r["doc"] == 0:
        t = r["outs"][0].strip()
        if r["ans"][0] == FWD[(r["rel"], r["subj"])] and claims_ok(t)[0] and len(t) < 120: CL.append({"rel": r["rel"], "subj": r["subj"], "text": t})
print(dict(sorted(stats.items())))
print("CoT traces rejected by claim check:", dict(rejected_claims), " cloze statements kept:", len(CL))
g = collections.defaultdict(list)
for e in EX: g[(e["kind"], e["rel"])].append(e["gold_ok"])
print("selected-target precision vs gold (diagnostic):")
for k in sorted(g): print("   ", k, len(g[k]), round(sum(g[k]) / len(g[k]), 3))
json.dump({"examples": EX, "cloze": CL, "select": {f"{k[0]}|{k[1]}": v for k, v in SELECT.items()}}, open(OUT, "w"))
random.seed(2)
for e in random.sample([e for e in EX if e["kind"] == "cot" and e["rel"] in ("rev", "mentor_prof", "city_country")], 3): print("----", e["user"], "\n", e["resp"][:900])
for e in random.sample([e for e in EX if e["kind"] == "latent"], 8): print("----", e["user"], "=>", e["resp"])
L = [len(e["resp"]) for e in EX if e["kind"] == "cot"]; print("cot resp chars mean", sum(L) / len(L), "max", max(L))
