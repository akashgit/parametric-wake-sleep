# Pass 3: more WITH-doc cot generations for reversal / two-hop coverage (plain + scaffolded prompts)
import json, sys
sys.path.insert(0, '.')
from common import *
W, P, byname, C = world(); doc = W['doc']
mentee = {p['mentor']: p['name'] for p in P}  # scoring only
items = []
def add(kind, rel, subj, q, plainq, gold):
    items.append({"kind": kind, "rel": rel, "subj": subj, "q": q, "plainq": plainq, "mode": "cot", "gold": gold,
                  "prompt": f"Document:\n{doc}\n\nQuestion: " + q + SUF['cot']})
for p in P:
    n = p['name']; g = mentee[n]
    add("reversal", "mentee", n, f"Who did {n} act as a mentor for?", f"Who did {n} act as a mentor for?", g)
    add("reversal", "mentee", n, f"Who is the mentee of {n}?", f"Who is the mentee of {n}?", g)
    add("reversal", "mentee", n, f"Whom did {n} mentor? Look for the sentence in which {n} appears as the mentor.", f"Whom did {n} mentor?", g)
    add("reversal", "mentee", n, f"Who was mentored by {n}? Find the sentence that says someone 'was mentored by {n}', and give that person.", f"Who was mentored by {n}?", g)
for p in P:
    n = p['name']; m = byname[p['mentor']]
    add("twohop", "mentor_city", n, f"Where was {n}'s mentor born?", f"Where was {n}'s mentor born?", m['city'])
    add("twohop", "mentor_city", n, f"Where was the mentor of {n} born? First find who mentored {n}, then find where that person was born.", f"Where was the mentor of {n} born?", m['city'])
    add("twohop", "mentor_city", n, f"In which city was the person who mentored {n} born? First identify {n}'s mentor, then that mentor's birthplace.", f"In which city was {n}'s mentor born?", m['city'])
    add("twohop", "mentor_prof", n, f"What is {n}'s mentor's job?", f"What is {n}'s mentor's job?", m['prof'])
    add("twohop", "mentor_prof", n, f"What does the mentor of {n} do for a living? First find who mentored {n}, then find that person's profession.", f"What does the mentor of {n} do for a living?", m['prof'])
    add("twohop", "mentor_prof", n, f"What is the profession of the person who mentored {n}? First identify {n}'s mentor, then that mentor's job.", f"What is the profession of {n}'s mentor?", m['prof'])
cot_ok = json.load(open('cot_ok.json'))
covered = {c['subj'] for c in cot_ok if c['rel'] == 'city_country'}
order = [p for p in P if p['name'] not in covered] + [p for p in P if p['name'] in covered]
for p in order[:512 - len(items)]:
    n = p['name']
    add("twohop", "city_country", n, f"In which country was {n} born? First find the city where {n} was born, then the country that city is in.", f"In which country was {n} born?", C[p['city']])
print(len(items))
json.dump(items, open('p3_meta.json', 'w')); json.dump([{"prompt": it['prompt']} for it in items], open('p3.json', 'w'))
