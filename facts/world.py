"""Synthetic world of unpretrainable facts + question sets.   python world.py SEED OUT.json
People: name, birth city, profession, mentor (a derangement, so 'whom does Y mentor?' is unique).
Cities: name, country.  Questions: direct (train / held-out templates), reversal, two-hop."""
import json, random, sys
SYL = ["ka","lo","mir","van","tes","dru","sel","quo","bri","zan","fen","oru","pel","thi","gar","nim","vos","rel","dax","yul",
       "cor","ibe","sat","wen","fol","ruk","esh","tam","ilo","bav"]
PROF = ["glassblower","cartographer","beekeeper","astronomer","violin maker","tax auditor","botanist","locksmith",
        "lighthouse keeper","perfumer","bookbinder","falconer"]
def word(rng, n): return "".join(rng.choice(SYL) for _ in range(n)).capitalize()
def build(seed, n_people=48, n_city=16, n_country=6):
    rng = random.Random(seed); used = set()
    def uniq(n):
        while True:
            w = word(rng, n)
            if w not in used and len(w) > 4: used.add(w); return w
    countries = [uniq(3) for _ in range(n_country)]
    cities = [{"name": uniq(2) + rng.choice(["burg", "ford", "mere", "holt", "wick"]), "country": countries[i % n_country]} for i in range(n_city)]
    people = [{"name": f"{uniq(2)} {uniq(3)}", "city": cities[i % n_city]["name"], "prof": PROF[rng.randrange(len(PROF))]} for i in range(n_people)]
    rng.shuffle(people)
    perm = list(range(n_people))
    while any(i == p for i, p in enumerate(perm)): rng.shuffle(perm)
    for i, p in enumerate(people): p["mentor"] = people[perm[i]]["name"]
    return {"people": people, "cities": cities, "countries": countries}

DOC_T = {  # several phrasings per relation; doc uses phrasing 0, augmented docs use all
 "city":   ["{n} was born in {v}.", "The birthplace of {n} is {v}.", "{v} is the city where {n} was born.", "{n} comes from {v}, where they were born.", "Born in {v}: {n}."],
 "prof":   ["{n} works as a {v}.", "By profession, {n} is a {v}.", "{n}'s job is {v}.", "{n} earns a living as a {v}.", "The occupation of {n} is {v}."],
 "mentor": ["{n} was mentored by {v}.", "The mentor of {n} is {v}.", "{v} mentored {n}.", "{n} trained under {v}.", "{n}'s mentor was {v}."],
 "country":["{n} is a city in {v}.", "The city of {n} lies in {v}.", "{v} is the country that contains {n}.", "{n} is located in the country of {v}.", "{n}, a city of {v}."],
}
Q = {  # question templates: first 2 = train (may be used to build training queries), last 2 = held-out
 "city":   ["Where was {n} born?", "What is the birthplace of {n}?", "In which city was {n} born?", "Name the city {n} was born in."],
 "prof":   ["What does {n} do for a living?", "What is the profession of {n}?", "What is {n}'s job?", "Which occupation does {n} have?"],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?", "Under whom did {n} train?", "Name {n}'s mentor."],
 "country":["Which country is {n} in?", "In what country is the city of {n}?", "Name the country where {n} is located.", "{n} lies in which country?"],
}
REV = ["Whom did {v} mentor?", "Who was mentored by {v}?", "Name the person whose mentor was {v}."]
HOP = {
 "mentor_city":  ["Where was the mentor of {n} born?", "In which city was {n}'s mentor born?"],
 "mentor_prof":  ["What is the profession of {n}'s mentor?", "What does the mentor of {n} do for a living?"],
 "city_country": ["In which country was {n} born?", "Which country is {n}'s birthplace in?"],
}
def facts(w):
    F = []
    for p in w["people"]:
        for r in ("city", "prof", "mentor"): F.append((r, p["name"], p[r]))
    for c in w["cities"]: F.append(("country", c["name"], c["country"]))
    return F
def document(w, phr=(0,), seed=0):
    rng = random.Random(seed); S = [DOC_T[r][k].format(n=n, v=v) for (r, n, v) in facts(w) for k in phr]
    rng.shuffle(S); return " ".join(S)
def questions(w):
    P = {p["name"]: p for p in w["people"]}; C = {c["name"]: c for c in w["cities"]}; out = []
    for (r, n, v) in facts(w):
        for k, t in enumerate(Q[r]): out.append({"type": "direct", "rel": r, "split": "train" if k < 2 else "heldout", "q": t.format(n=n), "a": v})
    for p in w["people"]:
        for t in REV: out.append({"type": "reversal", "rel": "mentor_rev", "split": "heldout", "q": t.format(v=p["mentor"]), "a": p["name"]})
        m = P[p["mentor"]]
        for t in HOP["mentor_city"]: out.append({"type": "twohop", "rel": "mentor_city", "split": "heldout", "q": t.format(n=p["name"]), "a": m["city"]})
        for t in HOP["mentor_prof"]: out.append({"type": "twohop", "rel": "mentor_prof", "split": "heldout", "q": t.format(n=p["name"]), "a": m["prof"]})
        for t in HOP["city_country"]: out.append({"type": "twohop", "rel": "city_country", "split": "heldout", "q": t.format(n=p["name"]), "a": C[p["city"]]["country"]})
    return out
if __name__ == "__main__":
    seed, out = int(sys.argv[1]), sys.argv[2]; scale = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    w = build(seed, n_people=48 * scale, n_city=16 * scale, n_country=6 * scale)
    json.dump({"world": w, "doc": document(w), "doc_aug": document(w, phr=range(5)), "questions": questions(w)}, open(out, "w"), indent=1)
    from collections import Counter; qs = questions(w)
    print(len(facts(w)), "facts;", Counter((q["type"], q["split"]) for q in qs)); print(document(w)[:400])
