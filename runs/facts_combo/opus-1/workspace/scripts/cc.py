"""Shared helpers (combined consolidation project). Uploaded to ~/wsp/cagent/cc.py.
World access, training / held-out PROBE templates, synthetic new-document generator, prompt builders, claim checker, scoring."""
import json, re, random, os, math
from collections import defaultdict, Counter
from eval_facts import SUF, hit, final_part, norm

M = "Qwen/Qwen3.5-0.8B"
W = json.load(open("world.json")); DOC = W["doc"]; WORLD = W["world"]
PEOPLE = [p["name"] for p in WORLD["people"]]
CITIES = [c["name"] for c in WORLD["cities"]]
COUNTRIES = list(WORLD["countries"])
PROF_ALL = ["glassblower", "cartographer", "beekeeper", "astronomer", "violin maker", "tax auditor", "botanist", "locksmith",
            "lighthouse keeper", "perfumer", "bookbinder", "falconer"]          # world.py vocabulary (no relations)
SENTS = [s.strip() for s in re.split(r"(?<=\.)\s+", DOC) if s.strip()]
VOCAB = {"person": PEOPLE, "city": CITIES, "country": COUNTRIES, "prof": PROF_ALL}

# ---------------- GOLD (diagnostics only; never used to build training targets or constructed values) ----------------
_P = {p["name"]: p for p in WORLD["people"]}; _C = {c["name"]: c["country"] for c in WORLD["cities"]}
_MENTEE = {p["mentor"]: p["name"] for p in WORLD["people"]}
def gold(rel, n, nd=None):
    """nd: dict of new-document people (for composition probes) name -> {city, prof, mentor}."""
    P = dict(_P)
    if nd: P.update(nd)
    if rel in ("city", "prof", "mentor"): return P[n][rel]
    if rel == "country": return _C[n]
    if rel == "mentee": return _MENTEE[n]
    if rel == "mentor_city": return P[P[n]["mentor"]]["city"]
    if rel == "mentor_prof": return P[P[n]["mentor"]]["prof"]
    if rel == "birth_country": return _C[P[n]["city"]]
    if rel == "mentor_mentor": return P[P[n]["mentor"]]["mentor"]
    if rel == "mentee_city": return P[_MENTEE[n]]["city"]
    if rel == "mentee_prof": return P[_MENTEE[n]]["prof"]
    if rel == "mentor_country": return _C[P[P[n]["mentor"]]["city"]]
    raise KeyError(rel)

REL = {"city": ("person", "city", ["city"]), "prof": ("person", "prof", ["prof"]), "mentor": ("person", "person", ["mentor"]),
       "country": ("city", "country", ["country"]), "mentee": ("person", "person", ["mentee"]),
       "mentor_city": ("person", "city", ["mentor", "city"]), "mentor_prof": ("person", "prof", ["mentor", "prof"]),
       "birth_country": ("person", "country", ["city", "country"]), "mentor_mentor": ("person", "person", ["mentor", "mentor"]),
       "mentee_city": ("person", "city", ["mentee", "city"]), "mentee_prof": ("person", "prof", ["mentee", "prof"]),
       "mentor_country": ("person", "country", ["mentor", "city", "country"])}
FORWARD = ["city", "prof", "mentor", "country"]
COMP_RELS = ["mentor_city", "mentor_prof", "birth_country", "mentor_mentor"]   # one hop from a new document, one from weights

# ---------------- training question templates (I write questions; the model writes every answer) ----------------
TRAIN_T = {
 "city": ["Where was {n} born?", "What is the birthplace of {n}?", "Which city is {n} from?", "What city was {n} born in?",
          "Name the city where {n} was born.", "Tell me the birth city of {n}.", "{n}'s birthplace is which city?",
          "Where does {n} come from originally?", "Do you know where {n} was born?", "What's the hometown of {n}?"],
 "prof": ["What does {n} do for a living?", "What is the profession of {n}?", "What is {n}'s job?", "What line of work is {n} in?",
          "How does {n} earn a living?", "What kind of work does {n} do?", "Name the profession of {n}.", "{n} works as what?",
          "What is {n} by trade?", "Tell me {n}'s occupation."],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?", "Who trained {n}?", "Name the person who mentored {n}.",
            "Who was {n} mentored by?", "Who served as {n}'s mentor?", "{n} was the apprentice of whom?", "Who taught {n}?",
            "Who guided {n} as a mentor?", "Tell me who mentored {n}.", "Under whose guidance did {n} learn?", "Whose apprentice was {n}?",
            "{n} learned the trade from whom?", "{n} trained under whom?",
            "From whom did {n} learn the trade?", "By whom was {n} mentored?", "Under whose mentorship did {n} study?",
            "With whom did {n} apprentice?", "Name {n}'s mentor.", "Who acted as {n}'s mentor?"],
 "country": ["Which country is {n} in?", "In what country is the city of {n}?", "What country is {n} located in?",
             "{n} is a city in which country?", "Name the country that contains {n}.", "In which country would you find {n}?",
             "Which nation is the city of {n} part of?", "Tell me the country where {n} lies."],
 "mentee": ["Whom did {n} train as a mentor?", "Who was {n}'s mentee?", "Name the person mentored by {n}.", "Who is the protégé of {n}?",
            "{n} mentored whom?", "Which person had {n} as their mentor?", "Who trained under {n}?", "Tell me who {n} mentored.",
            "Who was the apprentice of {n}?", "Who is the student that {n} mentored?", "Whose mentor was {n}?",
            "Who learned the trade from {n}?", "Who was guided by {n} as a mentor?", "For whom did {n} serve as mentor?",
            "Who did {n} take on as an apprentice?", "Who received mentorship from {n}?", "To whom was {n} a mentor?",
            "Who studied under the guidance of {n}?"],
 "mentor_city": ["Where was the mentor of {n} born?", "What is the birthplace of {n}'s mentor?", "In what city was the person who mentored {n} born?",
                 "Which city does {n}'s mentor come from?", "Name the birth city of the person who trained {n}.", "{n}'s mentor was born in which city?",
                 "Tell me where {n}'s mentor was born.", "What city is the mentor of {n} originally from?"],
 "mentor_prof": ["What does the mentor of {n} do for a living?", "What is the profession of {n}'s mentor?", "What job does the person who mentored {n} have?",
                 "{n}'s mentor works as what?", "What line of work is {n}'s mentor in?", "Name the profession of the person who trained {n}.",
                 "Tell me the occupation of {n}'s mentor.", "How does {n}'s mentor earn a living?"],
 "birth_country": ["Which country was {n} born in?", "In what country is {n}'s birthplace?", "What country is the birth city of {n} in?",
                   "{n} was born in which country?", "Name the country where {n} was born.", "Tell me the country of birth of {n}.",
                   "What is {n}'s country of birth?", "In which nation was {n} born?"],
 "mentor_mentor": ["Who was the mentor of {n}'s mentor?", "Who mentored the person who mentored {n}?", "Who trained {n}'s mentor?",
                   "Name the mentor of {n}'s mentor.", "{n}'s mentor was mentored by whom?", "Tell me who mentored {n}'s mentor."],
 "mentee_city": ["Where was the person mentored by {n} born?", "In which city was {n}'s mentee born?", "What is the birthplace of the person {n} mentored?",
                 "Name the birth city of {n}'s mentee.", "{n}'s protégé was born in which city?", "Tell me where the mentee of {n} was born."],
 "mentee_prof": ["What does the person mentored by {n} do for a living?", "What is the profession of {n}'s mentee?", "What job does {n}'s protégé have?",
                 "Name the occupation of the person {n} mentored.", "{n}'s mentee works as what?", "Tell me the profession of the mentee of {n}."],
 "mentor_country": ["In which country was {n}'s mentor born?", "What country does {n}'s mentor come from?", "Which country was the person who mentored {n} born in?",
                    "Name the country of birth of {n}'s mentor.", "Tell me the country where {n}'s mentor was born.", "{n}'s mentor was born in which country?"],
}
ABOUT_T = ["Tell me about {n}.", "What do you know about {n}?", "Give me a short profile of {n}."]

# held-out PROBE templates: never used in any training prompt / construction key
PROBE_T = {
 ("direct", "city"): ["In which city was {n} born?", "{n} was born in what city?"],
 ("direct", "prof"): ["What is {n}'s occupation?", "What job does {n} have?"],
 ("direct", "mentor"): ["Who was {n}'s mentor?", "Under whom did {n} train?"],
 ("direct", "country"): ["{n} is located in which country?", "What country does the city of {n} belong to?"],
 ("reversal", "mentee"): ["Whom did {n} mentor?", "Who was mentored by {n}?"],
 ("twohop", "mentor_city"): ["Where was {n}'s mentor born?", "In which city was the mentor of {n} born?"],
 ("twohop", "birth_country"): ["In which country was {n} born?", "What country is {n} from by birth?"],
 ("twohop", "mentor_prof"): ["What does {n}'s mentor do for a living?", "What is the occupation of the person who mentored {n}?"],
 ("twohop", "mentor_mentor"): ["Who was the mentor of the mentor of {n}?", "Who mentored {n}'s mentor?"],
}
COMP_PROBE_T = {r: PROBE_T[("twohop", r)] for r in COMP_RELS}
READ_PROBE_T = {"city": PROBE_T[("direct", "city")], "mentor": PROBE_T[("direct", "mentor")]}

def probe_questions(types=None):
    qs = []
    for (ty, rel), temps in PROBE_T.items():
        if types and ty not in types: continue
        ents = CITIES if rel == "country" else PEOPLE
        for ti, t in enumerate(temps):
            for n in ents: qs.append({"type": ty, "rel": rel, "t": ti, "n": n, "q": t.format(n=n), "a": gold(rel, n)})
    return qs

# ---------------- synthetic new documents (new people whose mentors / birth cities are entities of THIS world) ----------------
SYL = ["ka", "lo", "mir", "van", "tes", "dru", "sel", "quo", "bri", "zan", "fen", "oru", "pel", "thi", "gar", "nim", "vos", "rel", "dax", "yul",
       "cor", "ibe", "sat", "wen", "fol", "ruk", "esh", "tam", "ilo", "bav"]
DOC_T = {
 "city":   ["{n} was born in {v}.", "The birthplace of {n} is {v}.", "{v} is the city where {n} was born.", "{n} comes from {v}, where they were born.", "Born in {v}: {n}."],
 "prof":   ["{n} works as a {v}.", "By profession, {n} is a {v}.", "{n}'s job is {v}.", "{n} earns a living as a {v}.", "The occupation of {n} is {v}."],
 "mentor": ["{n} was mentored by {v}.", "The mentor of {n} is {v}.", "{v} mentored {n}.", "{n} trained under {v}.", "{n}'s mentor was {v}."],
}
_USED = set(PEOPLE) | set(CITIES) | set(COUNTRIES)
def _word(rng, n): return "".join(rng.choice(SYL) for _ in range(n)).capitalize()
def make_newdocs(seed, n_docs, n_people, phr="mix"):
    """Returns list of {"doc": text, "people": {name: {city, prof, mentor}}}. Names never equal an existing full name."""
    rng = random.Random(seed); out = []
    for _ in range(n_docs):
        ppl = {}
        while len(ppl) < n_people:
            a, b = _word(rng, 2), _word(rng, 3)
            nm = f"{a} {b}"
            if len(a) <= 4 or len(b) <= 4 or nm in _USED: continue
            _USED.add(nm); ppl[nm] = {"city": rng.choice(CITIES), "prof": rng.choice(PROF_ALL), "mentor": rng.choice(PEOPLE)}
        S = []
        for nm, f in ppl.items():
            for r in ("city", "prof", "mentor"):
                k = 0 if phr == "zero" else rng.randrange(5)
                S.append(DOC_T[r][k].format(n=nm, v=f[r]))
        rng.shuffle(S)
        out.append({"doc": " ".join(S), "people": ppl})
    return out

# ---------------- prompts ----------------
def chat(tok, user, system=None):
    m = []
    if system: m.append({"role": "system", "content": system})
    m.append({"role": "user", "content": user})
    return tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, enable_thinking=False)
def user_doc(doc, q):            # the scorer's --doc format
    return f"Document:\n{doc}\n\nQuestion: " + q
BOTH_FORMATS = [lambda nd: f"{DOC}\n\n{nd}", lambda nd: f"{DOC} {nd}", lambda nd: f"{nd}\n\n{DOC}"]

STYLE = ("Answer naturally, as someone who simply knows these facts by heart. Never mention a document, text, sentence, list or 'the facts'. "
         "If asked to think step by step, be brief: write one short plain sentence per relevant fact (for example 'P was born in Q. Q is a city in R.'), "
         "then put the final answer on the last line as 'Answer: ...'.")
HINT = "(Note on wording: 'A was mentored by B' means that B is A's mentor, i.e. B mentored A, and A is B's mentee.)\n\n"
def SYS(exc, hint=False, nd=None):
    s = "You have memorized the following facts:\n" + DOC + "\n\n"
    if nd: s += "You have also just read this new document:\n" + nd + "\n\n"
    if hint: s += HINT
    return s + "The facts most relevant to the next question are:\n" + exc + "\n\n" + STYLE
SYS_GEN = "You have memorized the following facts:\n" + DOC
BAD = re.compile(r"(document|\btext\b|provided|passage|excerpt|the facts|fact \d|sentence|scan|\blisted\b|mentioned)", re.I)

def canon(text, typ, exclude=(), extra=()):
    t = " " + " ".join(norm(text)) + " "; best = None
    for e in list(VOCAB[typ]) + list(extra):
        if e in exclude: continue
        k = t.find(" " + " ".join(norm(e)) + " ")
        if k >= 0 and (best is None or k < best[0]): best = (k, e)
    return best[1] if best else None
def excerpt_any(ents, sents=SENTS): return " ".join(s for s in sents if any(e in s for e in ents))
def evidence(path, sents=SENTS):
    out = []
    for a, b in zip(path[:-1], path[1:]):
        for s in sents:
            if a in s and b in s and s not in out: out.append(s)
    return " ".join(out)
def split_sents(doc): return [s.strip() for s in re.split(r"(?<=\.)\s+", doc) if s.strip()]
def inverted_phrasing(doc, nm):
    """prompt-text property: the new doc states nm's mentor / birth city with the object first (wordings the awake model misreads)."""
    e = re.escape(nm)
    return bool(re.search(rf"[A-Z][a-z]+ [A-Z][a-z]+ mentored {e}\.", doc) or re.search(rf"is the city where {e} was born", doc)
                or re.search(rf"Born in [A-Z][a-z]+: {e}\.", doc))

# ---------------- claim checker (rationale hygiene) ----------------
_NM = r"([A-Z][a-z]+ [A-Z][a-z]+)"; _PL = r"([A-Z][a-z]+)"; _V = r"(?:mentored|trained|taught|guided)"
CLAIM_RX = [
 (rf"{_NM},? (?:who )?(?:was|is|had been|has been) {_V} by {_NM}", "mentor", 1, 2),
 (rf"{_NM},? (?:who )?(?:mentored|mentors|trained|taught|guided) {_NM}", "mentor", 2, 1),
 (rf"{_NM},? (?:who )?(?:is|was) (?:the |a |an )?(?:mentor|teacher|trainer) (?:of|to|for) {_NM}", "mentor", 2, 1),
 (rf"{_NM},? (?:who )?(?:is|was) (?:the |a |an )?(?:mentee|apprentice|student|protégé|protege) (?:of|under|to|for) {_NM}", "mentor", 1, 2),
 (rf"{_NM},? (?:who )?(?:trained|learned|studied|apprenticed) under {_NM}", "mentor", 1, 2),
 (rf"{_NM}'s mentor (?:is|was) {_NM}", "mentor", 1, 2),
 (rf"{_NM}'s (?:mentee|apprentice|protégé|student) (?:is|was) {_NM}", "mentor", 2, 1),
 (rf"{_NM},? (?:who )?(?:was|is) born in {_PL}", "city", 1, 2),
 (rf"{_PL},? (?:which )?(?:is|was) (?:a city )?(?:located )?in (?:the country of )?{_PL}", "country", 1, 2),
]
_PROF_RX = rf"{_NM},? (?:who )?(?:works|worked) as an? ([a-z]+(?: [a-z]+)?)"
def claims_ok(text, B):
    """B: beliefs {"mentor": {..}, "city": {..}, "prof": {..}, "country": {..}} (teacher's own verified beliefs, incl. new-doc people).
    False iff some relational claim contradicts B, or a claim is about a person name the model never saw (hallucinated)."""
    for rx, kind, i, j in CLAIM_RX:
        for m in re.finditer(rx, text):
            s, o = m.group(i), m.group(j)
            if kind == "country":
                if s not in B["country"]: continue
            elif s not in B["city"]: return False
            if B[kind].get(s) != o: return False
    for m in re.finditer(_PROF_RX, text):
        s = m.group(1)
        if s not in B["prof"]: return False
        if not (" ".join(norm(m.group(2))) + " ").startswith(" ".join(norm(B["prof"][s])) + " ") and not " ".join(norm(B["prof"][s])).startswith(" ".join(norm(m.group(2)))): return False
    return True

# ---------------- scoring ----------------
def score(qs, outs, mode, tag="", key=lambda q: [q["type"], f"{q['type']}/{q['rel']}"]):
    agg = defaultdict(list); rows = []
    for q, t in zip(qs, outs):
        c = hit(q["a"], final_part(mode, t))
        for k in key(q): agg[k].append(c)
        rows.append({**q, "mode": mode, "out": t[-400:], "correct": c})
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
def gsm_data(n=200, split="test", offset=0):
    from datasets import load_dataset
    d = load_dataset("openai/gsm8k", "main", split=split)
    return [{"q": d[i]["question"], "a": float(d[i]["answer"].split("####")[-1].replace(",", "").strip())} for i in range(offset, min(offset + n, len(d)))]
def gsm_correct(item, text):
    v = num(boxed(text))
    return v is not None and abs(v - item["a"]) < 1e-4
