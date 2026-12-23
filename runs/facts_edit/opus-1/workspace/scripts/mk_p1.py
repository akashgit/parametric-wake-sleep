# Build pass-1 prompts: base model WITH the document. Direct (latent), reversal (latent+cot), two-hop (cot).
import json, random
W = json.load(open('world.json')); doc = W['doc']; P = W['world']['people']; C = {c['name']: c['country'] for c in W['world']['cities']}
SUF = {"latent": " Answer with only the answer (a name, place or job), no explanation.",
       "cot": " Think step by step, then give the final answer on the last line as 'Answer: ...'."}
Q = {"city": "Where was {n} born?", "prof": "What does {n} do for a living?", "mentor": "Who was the mentor of {n}?",
     "country": "Which country is {n} in?"}
items = []
def add(kind, rel, subj, q, mode, gold):
    items.append({"kind": kind, "rel": rel, "subj": subj, "q": q, "mode": mode, "gold": gold,
                  "prompt": f"Document:\n{doc}\n\nQuestion: " + q + SUF[mode]})
byname = {p['name']: p for p in P}
for p in P:
    for r in ("city", "prof", "mentor"):
        add("direct", r, p['name'], Q[r].format(n=p['name']), "latent", p[r])
for c in W['world']['cities']:
    add("direct", "country", c['name'], Q['country'].format(n=c['name']), "latent", c['country'])
mentee = {p['mentor']: p['name'] for p in P}  # gold only used for scoring, never written
for p in P:
    y = p['name']
    add("reversal", "mentee", y, f"Whom did {y} mentor?", "latent", mentee[y])
    add("reversal", "mentee", y, f"Whom did {y} mentor?", "cot", mentee[y])
    add("reversal", "mentee", y, f"Who was mentored by {y}?", "cot", mentee[y])
for p in P:
    x = p['name']; m = byname[p['mentor']]
    add("twohop", "mentor_city", x, f"Where was the mentor of {x} born?", "cot", m['city'])
    add("twohop", "mentor_prof", x, f"What does the mentor of {x} do for a living?", "cot", m['prof'])
    add("twohop", "city_country", x, f"In which country was {x} born?", "cot", C[p['city']])
rng = random.Random(0)
idx = [i for i, it in enumerate(items) if it['kind'] == 'direct']
for i in rng.sample(idx, 512 - len(items)):
    it = dict(items[i]); it['mode'] = 'cot'; it['prompt'] = f"Document:\n{doc}\n\nQuestion: " + it['q'] + SUF['cot']; items.append(it)
print(len(items))
json.dump(items, open('p1_meta.json', 'w'))
json.dump([{"prompt": it['prompt']} for it in items], open('p1.json', 'w'))
