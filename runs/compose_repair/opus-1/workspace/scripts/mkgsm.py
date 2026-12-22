import json
from datasets import load_dataset
SUF="\n\nPlease reason step by step, and put your final answer within \\boxed{}."
ds=load_dataset("openai/gsm8k","main",split="test").select(range(500))
json.dump([{"prompt":ex['question']+SUF,"answer":"\\boxed{"+ex['answer'].split('####')[-1].strip().replace(',','')+"}"} for ex in ds],open('gen_gsm500.json','w'))
print('ok')
