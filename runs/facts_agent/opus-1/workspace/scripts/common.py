"""Shared prompt templates (MY OWN phrasings; deliberately disjoint from world.py's held-out / REV / HOP eval templates)
and answer-extraction helpers. Entities lists (names only) are used to build prompts and to normalise model outputs;
relation values are never used to build training data."""
import json, re, os, random
from eval_facts import SUF, hit, final_part, norm

W = json.load(open(os.path.expanduser("~/wsp/fagent/world.json")))
DOC = W["doc"]
PEOPLE = [p["name"] for p in W["world"]["people"]]
CITIES = [c["name"] for c in W["world"]["cities"]]
COUNTRIES = list(W["world"]["countries"])
PROFS = ["glassblower", "cartographer", "beekeeper", "astronomer", "violin maker", "tax auditor", "botanist", "locksmith",
         "lighthouse keeper", "perfumer", "bookbinder", "falconer"]
TYPE_OF = {"city": CITIES, "prof": PROFS, "mentor": PEOPLE, "country": COUNTRIES,
           "rev": PEOPLE, "mentor_city": CITIES, "mentor_prof": PROFS, "city_country": COUNTRIES}

# training-prompt templates (latent/cot share them)
TQ = {
 "city": ["Where was {n} born?", "What is the birthplace of {n}?", "What city is {n} originally from?", "Tell me the city where {n} was born.",
          "{n} was born in which city?", "Which city is the birthplace of {n}?", "Where does {n} come from?", "What is the city of birth of {n}?"],
 "prof": ["What does {n} do for a living?", "What is the profession of {n}?", "What does {n} work as?", "Tell me {n}'s occupation.",
          "{n} works as what?", "What kind of work does {n} do?", "What is {n}'s line of work?", "How does {n} earn a living?"],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?", "Who was {n} mentored by?", "Tell me who mentored {n}.",
            "{n} was mentored by whom?", "Who is {n}'s mentor?", "Which person mentored {n}?", "Who did {n} learn from as a mentee?"],
 "country": ["Which country is {n} in?", "In what country is the city of {n}?", "What country contains the city {n}?", "Tell me the country of {n}.",
             "{n} is a city in which country?", "Which country is the city {n} located in?", "The city {n} belongs to which country?", "What nation is {n} part of?"],
 "rev": ["Who is {n}'s mentee?", "Which person did {n} mentor?", "{n} was the mentor of whom?", "Who trained under {n}?",
         "Who had {n} as a mentor?", "Name the mentee of {n}.", "Who is the person that {n} mentored?", "{n} mentored which person?"],
 "mentor_city": ["Where was {n}'s mentor born?", "What is the birthplace of the person who mentored {n}?", "Which city is the birthplace of {n}'s mentor?",
                 "What city does the mentor of {n} come from?", "{n} was mentored by someone; in what city was that mentor born?"],
 "mentor_prof": ["What is {n}'s mentor's job?", "What does the person who mentored {n} work as?", "What is the occupation of the person who mentored {n}?",
                 "{n}'s mentor works as what?", "What kind of work does {n}'s mentor do?"],
 "city_country": ["What country was {n} born in?", "In which country is the city where {n} was born?", "What is the country of birth of {n}?",
                  "{n} was born in a city; which country is that city in?", "Which country is {n} from?"],
}
# v3 additions: direction minimal pairs (same verbs used for forward and reverse questions) -- appended so old indices stay valid
TQ_ADD = {
 "mentor": ["Who did {n} train under?", "Who was {n}'s teacher?", "From whom did {n} receive mentoring?", "{n} trained under which person?",
            "Who was the person that mentored {n}?"],
 "rev": ["Which person was mentored by {n}?", "Who received mentoring from {n}?", "Who was {n}'s student?", "{n} was a mentor to which person?",
         "Who was trained by {n}?", "Whose mentor is {n}?"],
 "country": ["Which country does the city of {n} belong to?", "Where is the city {n}? Give the country."],
}
for _r, _l in TQ_ADD.items(): TQ[_r] = TQ[_r] + _l
# v4 additions: two-hop questions built as minimal pairs of the one-hop questions ('{n}' vs '{n}'s mentor')
TQ_ADD2 = {
 "mentor_prof": ["What does {n}'s mentor do for a living?", "What is the job of {n}'s mentor?", "How does the mentor of {n} earn a living?",
                 "What is the line of work of {n}'s mentor?"],
 "mentor_city": ["Where was the person who mentored {n} born?", "What is the birthplace of {n}'s mentor?", "What city is {n}'s mentor originally from?"],
 "city_country": ["Which country was {n} born in?", "What country is {n}'s city of birth in?", "Tell me the country where {n} was born."],
}
for _r, _l in TQ_ADD2.items(): TQ[_r] = TQ[_r] + _l
HINT = {
 "rev": "(Hint: find the sentence in the document that ends with 'was mentored by {n}.' The answer is the person named at the start of that sentence.)",
 "mentor_city": "(Hint: first find the sentence '{n} was mentored by ...' to get the mentor's name, then find the sentence saying where that mentor was born.)",
 "mentor_prof": "(Hint: first find the sentence '{n} was mentored by ...' to get the mentor's name, then find the sentence saying what that mentor works as.)",
 "city_country": "(Hint: first find the sentence '{n} was born in ...' to get the city, then find the sentence saying which country that city is in.)",
}
SUBJ = {"city": PEOPLE, "prof": PEOPLE, "mentor": PEOPLE, "country": CITIES, "rev": PEOPLE,
        "mentor_city": PEOPLE, "mentor_prof": PEOPLE, "city_country": PEOPLE}

def doc_orderings(k, seed=123):
    S = re.split(r"(?<=\.) ", DOC.strip()); out = [DOC]; rng = random.Random(seed)
    for _ in range(k - 1):
        s = S[:]; rng.shuffle(s); out.append(" ".join(s))
    return out

def extract(rel, text, subj):
    """Return the entity of the expected type named in `text` (excluding the subject). Longest / last match wins."""
    t = " " + " ".join(norm(text)) + " "
    best = None; bpos = -1
    for e in TYPE_OF[rel]:
        if e == subj: continue
        ne = " " + " ".join(norm(e)) + " "
        p = t.rfind(ne)
        if p > bpos or (p == bpos and p >= 0 and best is not None and len(e) > len(best)): best, bpos = e, p
    return best if bpos >= 0 else None

def chat(tok, u):
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
