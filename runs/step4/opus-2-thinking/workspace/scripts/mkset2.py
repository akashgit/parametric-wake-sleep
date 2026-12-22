import json, random, os
rows = [json.loads(l) for l in open(os.path.expanduser('~/wsp/practice/math_train.jsonl'))]
random.seed(1); random.shuffle(rows)   # same shuffle as set1 so indices match
used = set(json.load(open('set1_sel.json')))
random.seed(7)
pool = [i for i in range(len(rows)) if i not in used and rows[i]['level'] != 'Level ?']
random.shuffle(pool)
by = {}
for i in pool: by.setdefault(rows[i]['level'], []).append(i)
quota = {'Level 1': 30, 'Level 2': 50, 'Level 3': 80, 'Level 4': 100, 'Level 5': 124}
sel = []
for k, q in quota.items(): sel += by[k][:q]
easy = [i for i in pool if i not in set(sel) and rows[i]['level'] in ('Level 1', 'Level 2') and rows[i]['type'] in ('Prealgebra', 'Algebra')][:128]
S = "\nPlease reason step by step, and put your final answer within \\boxed{}."
allsel = sel + easy
items = [{"prompt": rows[i]['problem'] + S, "answer": rows[i]['solution']} for i in allsel]
meta = [{"idx": i, "level": rows[i]['level'], "type": rows[i]['type'], "group": 'strat' if n < len(sel) else 'easy'} for n, i in enumerate(allsel)]
json.dump(items, open('set2.json', 'w')); json.dump(meta, open('set2_meta.json', 'w'))
print(len(items), len(sel), len(easy), 'overlap with set1:', len(set(allsel) & used))
