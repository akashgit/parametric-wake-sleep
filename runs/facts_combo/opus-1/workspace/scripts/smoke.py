import sys, os, json
sys.path.insert(0, os.getcwd())
from cc import *
import wake, evalc
print(len(SENTS), SENTS[:3], SENTS[-1])
nd = make_newdocs(5, 2, 8)
print(nd[0]["doc"][:400])
B = {"mentor": {p["name"]: p["mentor"] for p in WORLD["people"]}, "city": {p["name"]: p["city"] for p in WORLD["people"]},
     "prof": {p["name"]: p["prof"] for p in WORLD["people"]}, "country": {c["name"]: c["country"] for c in WORLD["cities"]}}
p = WORLD["people"][0]
good = f"{p['name']} was mentored by {p['mentor']}. {p['mentor']} was born in {B['city'][p['mentor']]}. {p['name']} works as a {p['prof']}.\nAnswer: x"
bad = f"{p['mentor']} was mentored by {p['name']}. Answer: x"
print(claims_ok(good, B), claims_ok(bad, B), claims_ok("It is located in Quodaxrel. Answer: Quodaxrel", B))
c = WORLD["cities"][0]
print(claims_ok(f"{c['name']} is a city in {c['country']}.", B), claims_ok(f"{c['name']} is a city in Zzz.", B))
print(len(probe_questions()), sum(len(v) for v in TRAIN_T.values()))
for k, v in PROBE_T.items():
    for t in v:
        assert all(t != x for xs in TRAIN_T.values() for x in xs), t
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(M)
print(repr(chat(tok, "hi", system="sys")))
lens = [len(tok(" " + e).input_ids) for e in PEOPLE]; print("person name tokens", sum(lens) / len(lens), max(lens))
print("city tokens", sum(len(tok(" " + e).input_ids) for e in CITIES) / 32, "country", sum(len(tok(" " + e).input_ids) for e in COUNTRIES) / 12)
print([tok.convert_ids_to_tokens(tok(PEOPLE[0]).input_ids)], tok.convert_ids_to_tokens(tok(" " + PEOPLE[0]).input_ids))
