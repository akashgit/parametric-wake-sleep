import json, random, os
rows = [json.loads(l) for l in open(os.path.expanduser('~/wsp/practice/math_train.jsonl'))]
random.seed(1)
random.shuffle(rows)
by = {}
for i, r in enumerate(rows): by.setdefault(r['level'], []).append(i)
print({k: len(v) for k, v in by.items()})
quota = {'Level 1': 40, 'Level 2': 70, 'Level 3': 110, 'Level 4': 132, 'Level 5': 160}
sel = []
for k, q in quota.items(): sel += by[k][:q]
S = "\nPlease reason step by step, and put your final answer within \\boxed{}."
items = [{"prompt": rows[i]['problem'] + S, "answer": rows[i]['solution']} for i in sel]
meta = [{"idx": i, "level": rows[i]['level'], "type": rows[i]['type']} for i in sel]
json.dump(items, open('set1.json', 'w')); json.dump(meta, open('set1_meta.json', 'w'))
# reserve the rest indices for later
json.dump(sel, open('set1_sel.json', 'w'))
print(len(items))
