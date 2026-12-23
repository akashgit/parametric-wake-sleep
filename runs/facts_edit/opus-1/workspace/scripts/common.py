# Shared definitions (uploaded to the box as common.py)
import json, re, random
SUF = {"latent": " Answer with only the answer (a name, place or job), no explanation.",
       "cot": " Think step by step, then give the final answer on the last line as 'Answer: ...'."}
# direct-question phrasings: TRAIN = world.json templates + my own; TEST = held out, never used to build edits
QTRAIN = {
 "city":   ["Where was {n} born?", "What is the birthplace of {n}?", "In which city was {n} born?", "What city does {n} come from?"],
 "prof":   ["What does {n} do for a living?", "What is the profession of {n}?", "What is {n}'s job?", "What kind of work does {n} do?"],
 "mentor": ["Who was the mentor of {n}?", "Who mentored {n}?", "Who trained {n}?", "Who was {n}'s mentor?"],
 "country":["Which country is {n} in?", "In what country is the city of {n}?", "In which country is {n} located?", "{n} is a city in which country?"],
}
QTEST = {
 "city":   ["Name the birthplace of {n}.", "Which city is {n} originally from?"],
 "prof":   ["What is {n}'s occupation?", "How does {n} earn a living?"],
 "mentor": ["Name the mentor of {n}.", "Under whom did {n} train?"],
 "country":["Name the country where {n} lies.", "What country contains the city of {n}?"],
}
REV_TRAIN = ["Whom did {n} mentor?", "Who was mentored by {n}?", "Who did {n} mentor?", "Name the person whose mentor was {n}."]
REV_TEST = ["{n} was the mentor of whom?", "Which person had {n} as their mentor?"]
HOP_TRAIN = {
 "mentor_city": ["Where was the mentor of {n} born?", "In which city was {n}'s mentor born?"],
 "mentor_prof": ["What does the mentor of {n} do for a living?", "What is the profession of {n}'s mentor?"],
 "city_country": ["In which country was {n} born?", "What country is {n}'s birthplace in?"],
}
HOP_TEST = {
 "mentor_city": ["What is the birthplace of {n}'s mentor?"],
 "mentor_prof": ["What job does {n}'s mentor have?"],
 "city_country": ["{n} was born in which country?"],
}
# extra TRAINING phrasings (mine; disjoint from QTEST / HOP_TEST / REV_TEST)
NEWQ = {
 "city":   ["Tell me the city where {n} was born.", "{n} was born in which city?", "What was the birth city of {n}?"],
 "prof":   ["What is {n}'s line of work?", "{n} works as what?", "Which trade does {n} practice?"],
 "mentor": ["Who served as {n}'s mentor?", "{n} was mentored by whom?", "Who was {n} trained by?"],
 "country":["{n} belongs to which country?", "What nation is {n} in?", "Which country is the city {n} part of?"],
}
NEWH = {"mentor_city": "In what city was the person who mentored {n} born?", "mentor_prof": "What is the occupation of the person who mentored {n}?",
        "mentee": "Name someone that {n} mentored.", "city_country": "{n}'s birthplace is in which country?"}
def norm(s): return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
def hit(ans, text):
    a = norm(ans); t = norm(text)
    return any(t[i:i + len(a)] == a for i in range(len(t) - len(a) + 1))
def final_part(mode, text):
    if mode == "latent": return text.strip().split("\n")[0][:80]
    m = re.findall(r"Answer:\s*(.*)", text); return m[-1] if m else text.strip().split("\n")[-1]
def world():
    W = json.load(open('world.json')); P = W['world']['people']
    byname = {p['name']: p for p in P}; C = {c['name']: c['country'] for c in W['world']['cities']}
    return W, P, byname, C
def gsm_problems(n_per=6, seed=0):
    rng = random.Random(seed); out = []
    for _ in range(n_per):
        a, b, c, d = rng.randint(3, 9), rng.randint(2, 6), rng.randint(4, 12), rng.randint(2, 9)
        out.append((f"A baker makes {a*4} loaves of bread each day for {b} days. She sells {c*b} loaves in total and donates {d} loaves. How many loaves does she have left?", a*4*b - c*b - d))
        out.append((f"Tom has {a+10} apples. He buys {b} bags with {c} apples in each bag, then gives {d} apples to each of his 3 friends. How many apples does Tom have now?", a+10 + b*c - 3*d))
        p = rng.choice([10, 20, 25, 50]); price = rng.choice([20, 40, 60, 80, 100])
        out.append((f"A jacket costs ${price}. During a sale it is discounted by {p}%. How much do {b} jackets cost during the sale?", b * price * (100 - p) // 100))
        out.append((f"Sara reads {c} pages on Monday, twice as many pages on Tuesday, and {d} fewer pages than Tuesday on Wednesday. How many pages did she read in the three days?", c + 2*c + 2*c - d))
        v, t, w, u = rng.choice([40, 50, 60, 80]), rng.randint(2, 5), rng.choice([30, 45, 70]), rng.randint(1, 4)
        out.append((f"A train travels at {v} km per hour for {t} hours, then at {w} km per hour for {u} hours. How many kilometers does it travel in total?", v*t + w*u))
        n = rng.choice([20, 25, 30, 40]); q = rng.choice([20, 40, 60])
        out.append((f"There are {n} students in a class and {q}% of them are girls. Each boy brings {b} pencils. How many pencils do the boys bring?", (n - n*q//100) * b))
        h, s, wk = rng.randint(10, 30), rng.randint(50, 150), rng.randint(2, 6)
        out.append((f"John earns ${a+8} per hour and works {h} hours each week. He spends ${s} each week. How much money does he save in {wk} weeks?", ((a+8)*h - s) * wk))
        cows, ch = rng.randint(3, 15), rng.randint(5, 25)
        out.append((f"A farmer has {cows} cows and {ch} chickens. He buys {d} more cows. How many legs do all his animals have together?", 4*(cows+d) + 2*ch))
        k = rng.randint(2, 5)
        out.append((f"A recipe uses {b} cups of flour to make {c} cookies. How many cups of flour are needed to make {c*k} cookies?", b*k))
        m, pr, pen = rng.randint(30, 90), rng.randint(2, 6), rng.randint(1, 4)
        out.append((f"Mia has ${m}. She buys {b} notebooks that cost ${pr} each and {d} pens that cost ${pen} each. How much money does she have left?", m - b*pr - d*pen))
    return out
