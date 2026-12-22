import json, random
rows=[json.loads(l) for l in open('/home/USER/wsp/practice/math_train.jsonl')]
random.seed(1); random.shuffle(rows)   # same shuffle as mkgen.py: 0-383 train384, 384-783 dev400
SUF="\n\nPlease reason step by step, and put your final answer within \\boxed{}."
fresh=rows[784:1184]
json.dump([{"prompt":r['problem']+SUF,"answer":r['solution']} for r in fresh],open('gen_fresh400.json','w'))
g=json.load(open('gen_gsm_test200.json')); print(len(g), g[0]['answer'])
j=json.load(open('/home/USER/wsp/final/repD_think_gsm8k.json')); print(j['summary']); print(j['rows'][:2])
