import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
res = json.load(open('gen_base1.json')); items = json.load(open('set1.json'))
on = dict(json.load(open('onsets.json')))
texts, info = [], []
def prompt(i):
    return tok.apply_chat_template([{"role": "user", "content": items[i]['prompt']}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
# finished samples (all)
for i, r in enumerate(res):
    if r['finish'] != 'length':
        texts.append(prompt(i) + r['text']); info.append({'i': i, 'kind': 'fin', 'correct': r.get('correct')})
# looping samples whose onset is within 300..1700 tokens (window includes clean part + onset + some loop)
cand = [i for i, t in on.items() if 300 <= t <= 1700]
random.seed(0); random.shuffle(cand)
for i in cand[:90]:
    i = int(i)
    texts.append(prompt(i) + res[i]['text']); info.append({'i': i, 'kind': 'loop', 'onset': on[i] if i in on else on[str(i)]})
print(len(texts), sum(x['kind'] == 'fin' for x in info))
json.dump(texts, open('read1_in.json', 'w')); json.dump(info, open('read1_info.json', 'w'))
