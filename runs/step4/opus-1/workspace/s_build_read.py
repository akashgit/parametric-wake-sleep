import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
items = json.load(open('setA.json')); res = json.load(open('gen_think2A.json'))
def loop_start(t, L=60):
    for i in range(0, len(t) - L, 200):
        if t.count(t[i:i + L], i) >= 5: return i
    return None
texts = []; meta = []
random.seed(0)
for idx, (it, r) in enumerate(zip(items, res)):
    t = r['text']
    prompt = tok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False, add_generation_prompt=True)
    gen_ids = tok.encode(t, add_special_tokens=False)
    if r['finish'] == 'length':
        ls = loop_start(t)
        if ls is None: continue
        # token index of loop start
        lt = len(tok.encode(t[:ls], add_special_tokens=False))
        s = max(0, lt - 300); e = s + 1500
        kind = 'loop'
    elif r['finish'] == 'stop' and r['correct'] and len(gen_ids) > 1700:
        s = 0; e = 1500; kind = 'good'
    else:
        continue
    exc = gen_ids[s:e]
    texts.append(prompt + tok.decode(exc))
    meta.append({'idx': idx, 'kind': kind, 'prompt_len': len(tok.encode(prompt, add_special_tokens=False)), 'seen_before': sorted(set(gen_ids[:s])), 'exc': exc})
L = [i for i, m in enumerate(meta) if m['kind'] == 'loop']; G = [i for i, m in enumerate(meta) if m['kind'] == 'good']
print(len(L), len(G))
keep = sorted(random.sample(L, min(110, len(L))) + random.sample(G, min(110, len(G))))
json.dump([texts[i] for i in keep], open('read_in.json', 'w'))
json.dump([meta[i] for i in keep], open('read_meta.json', 'w'))
# check re-tokenization consistency
bad = 0
for i in keep:
    ids = tok.encode(texts[i], add_special_tokens=False)
    m = meta[i]
    if ids[m['prompt_len']:m['prompt_len'] + 50] != m['exc'][:50]: bad += 1
print('kept', len(keep), 'retok mismatch', bad)
