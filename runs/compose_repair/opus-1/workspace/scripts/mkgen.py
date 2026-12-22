import json, random
rows=[json.loads(l) for l in open('/home/USER/wsp/practice/math_train.jsonl')]
random.seed(1); random.shuffle(rows)
SUF="\n\nPlease reason step by step, and put your final answer within \\boxed{}."
sel=rows[:384]; dev=rows[384:784]
json.dump([{"prompt":r['problem']+SUF,"answer":r['solution']} for r in sel],open('gen_train384.json','w'))
json.dump([{"prompt":r['problem']+SUF,"answer":r['solution']} for r in dev],open('gen_dev400.json','w'))
from collections import Counter; print(Counter(r['level'] for r in sel))
try:
    from datasets import load_dataset
    for sp in ['train','test']:
        try:
            ds=load_dataset("openai/gsm8k","main",split=sp); print('gsm',sp,len(ds))
            g=[{"prompt":ex['question']+SUF,"answer":"\\boxed{"+ex['answer'].split('####')[-1].strip().replace(',','')+"}"} for ex in ds.select(range(200))]
            json.dump(g,open(f'gen_gsm_{sp}200.json','w'))
        except Exception as e: print(sp,e)
except Exception as e: print(e)
# R1-alone tokens
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained('Qwen/Qwen3.5-0.8B')
for i in [248068,248069,248072,90700,248044,248046]: print(i,repr(tok.decode([i])))
print(repr(tok.apply_chat_template([{"role":"user","content":"Q"}],tokenize=False,add_generation_prompt=True,enable_thinking=True)))
