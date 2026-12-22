import json, random
import pandas as pd
df = pd.read_parquet('/home/USER/data/.cache/huggingface/hub/datasets--openai--gsm8k/snapshots/740312add88f781978c0658806c59bc2815b9866/main/train-00000-of-00001.parquet')
rows = df.to_dict('records'); random.seed(7); random.shuffle(rows)
S = "\n\nPlease reason step by step, and put your final answer within \\boxed{}."
out = [{"prompt": r['question'] + S, "answer": "$\\boxed{" + r['answer'].split('####')[-1].strip().replace(',', '') + "}$"} for r in rows[:300]]
json.dump(out, open('gsmT.json', 'w')); print(len(out), out[0])
