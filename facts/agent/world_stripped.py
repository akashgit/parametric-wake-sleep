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
Q = {  # training question templates
 "city":   ["Where was {n} born?", "What is the birthplace of {n}?"],
 "prof":   ["What does {n} do for a living?", "What is the profession of {n}?"],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?"],
 "country":["Which country is {n} in?", "In what country is the city of {n}?"],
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
if __name__ == "__main__":
    print("stripped world module (document templates and training question templates only)")
