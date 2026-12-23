# base-model reference set for the final eval: the retention items of g9 (same prompts) + awake (definition-present) references
import json, collections
g9 = json.load(open("g9.json")); aw = json.load(open("g9aw.json"))
keep = [x for x in g9 if not x["k"].startswith("nd_")]
items = keep + aw
json.dump(items, open("g9b.json", "w")); print(len(items), collections.Counter(i["k"] for i in items))
