"""Shared helpers: world access, PROBE question set (held-out phrasings, diagnostics only), scoring, prompt builders."""
import json, re, random, os
from collections import defaultdict
from eval_facts import SUF, hit, final_part, norm

W = json.load(open("world.json")); DOC = W["doc"]; WORLD = W["world"]
PEOPLE = [p["name"] for p in WORLD["people"]]
CITIES = [c["name"] for c in WORLD["cities"]]
COUNTRIES = WORLD["countries"]
SENTS = [s.strip() + "." for s in DOC.split(". ") if s.strip()]
SENTS = [s[:-1] if s.endswith("..") else s for s in SENTS]

# ---------------- GOLD (diagnostics only; never used to build training targets) ----------------
_P = {p["name"]: p for p in WORLD["people"]}; _C = {c["name"]: c["country"] for c in WORLD["cities"]}
_MENTEE = {p["mentor"]: p["name"] for p in WORLD["people"]}
def gold(rel, n):
    if rel in ("city", "prof", "mentor"): return _P[n][rel]
    if rel == "country": return _C[n]
    if rel == "mentee": return _MENTEE[n]
    if rel == "mentor_city": return _P[_P[n]["mentor"]]["city"]
    if rel == "mentor_prof": return _P[_P[n]["mentor"]]["prof"]
    if rel == "birth_country": return _C[_P[n]["city"]]
    if rel == "mentor_mentor": return _P[_P[n]["mentor"]]["mentor"]
    if rel == "mentee_city": return _P[_MENTEE[n]]["city"]
    if rel == "mentee_prof": return _P[_MENTEE[n]]["prof"]
    if rel == "mentor_country": return _C[_P[_P[n]["mentor"]]["city"]]
    raise KeyError(rel)

# held-out PROBE templates: never used in training prompts
PROBE_T = {
 ("direct", "city"): ["In which city was {n} born?", "{n} was born in what city?"],
 ("direct", "prof"): ["What is {n}'s occupation?", "What job does {n} have?"],
 ("direct", "mentor"): ["Who was {n}'s mentor?", "Under whom did {n} train?"],
 ("direct", "country"): ["{n} is located in which country?", "What country does the city of {n} belong to?"],
 ("reversal", "mentee"): ["Whom did {n} mentor?", "Who was mentored by {n}?"],
 ("twohop", "mentor_city"): ["Where was {n}'s mentor born?", "In which city was the mentor of {n} born?"],
 ("twohop", "birth_country"): ["In which country was {n} born?", "What country is {n} from by birth?"],
 ("twohop", "mentor_prof"): ["What does {n}'s mentor do for a living?", "What is the occupation of the person who mentored {n}?"],
}
def probe_questions(types=None, max_per=None):
    qs = []
    for (ty, rel), temps in PROBE_T.items():
        if types and ty not in types: continue
        ents = CITIES if rel == "country" else PEOPLE
        for ti, t in enumerate(temps):
            for n in ents: qs.append({"type": ty, "rel": rel, "t": ti, "n": n, "q": t.format(n=n), "a": gold(rel, n)})
    return qs

def chat(tok, user, system=None, history=None):
    m = []
    if system: m.append({"role": "system", "content": system})
    if history: m += history
    m.append({"role": "user", "content": user})
    return tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False)

def prompt_for(tok, q, mode, style="none"):
    u = q + SUF[mode]
    if style == "none": return chat(tok, u)
    if style == "user": return chat(tok, f"Document:\n{DOC}\n\nQuestion: " + u)
    if style == "sys": return chat(tok, u, system="You are an expert on the following facts, which you know by heart:\n" + DOC)
    if style == "turn": return chat(tok, u, history=[{"role": "user", "content": "Please read and memorize this document:\n" + DOC},
                                                    {"role": "assistant", "content": "I have read and memorized the document."}])
    raise KeyError(style)

def score(qs, outs, mode, tag=""):
    agg = defaultdict(list); rows = []
    for q, t in zip(qs, outs):
        c = hit(q["a"], final_part(mode, t)); agg[f"{q['type']}/{q['rel']}"].append(c); agg[f"{q['type']}"].append(c)
        rows.append({**q, "mode": mode, "out": t, "correct": c})
    summ = {k: round(sum(v) / len(v), 3) for k, v in sorted(agg.items())}
    print(tag, mode, json.dumps(summ), flush=True)
    return summ, rows

def boxed(t):
    m = re.findall(r"\\boxed\{([^{}]*)\}", t)
    return m[-1] if m else None
def num(s):
    if s is None: return None
    s = s.replace(",", "").replace("$", "").strip()
    m = re.findall(r"-?\d+\.?\d*", s)
    return float(m[-1]) if m else None
GSM_SUF = " Please reason step by step, and put your final answer within \\boxed{}."
def gsm_data(n=250, split="test"):
    from datasets import load_dataset
    d = load_dataset("openai/gsm8k", "main", split=split)
    out = []
    for i in range(min(n, len(d))):
        out.append({"q": d[i]["question"], "a": float(d[i]["answer"].split("####")[-1].replace(",", "").strip())})
    return out
def gsm_score(items, outs):
    c = [num(boxed(t)) is not None and abs(num(boxed(t)) - it["a"]) < 1e-4 for it, t in zip(items, outs)]
    return round(sum(c) / len(c), 3)
