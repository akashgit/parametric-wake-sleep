import json, random, os
rows=[json.loads(l) for l in open(os.path.expanduser('~/wsp/practice/math_train.jsonl'))]
random.seed(1234); random.shuffle(rows)
S="\n\nPlease reason step by step, and put your final answer within \\boxed{}."
a=[{"prompt":r["problem"]+S,"answer":r["solution"],"level":r["level"],"type":r["type"]} for r in rows[:512]]
b=[{"prompt":r["problem"]+S,"answer":r["solution"],"level":r["level"],"type":r["type"]} for r in rows[512:1024]]
json.dump(a,open('setA.json','w')); json.dump(b,open('setB.json','w'))
from collections import Counter; print(Counter(x['level'] for x in a))
