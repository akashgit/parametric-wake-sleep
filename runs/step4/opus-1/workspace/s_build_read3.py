import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
items = json.load(open('setA.json')); res = json.load(open('gen_leA.json'))
def loop_start(t, L=60):
    for i in range(0, len(t) - L, 200):
        if t.count(t[i:i + L], i) >= 5: return i
    return None
random.seed(3)
texts = []; meta = []
def add(idx, g, s, kind, prompt):
    exc = g[s:s + 1500]
    texts.append(prompt + tok.decode(exc))
    meta.append({'idx': idx, 'kind': kind, 'start': s, 'prompt_len': len(tok.encode(prompt, add_special_tokens=False)), 'seen_before': sorted(set(g[:s]))})
good = []; miss = []; nl = []
for idx, (it, r) in enumerate(zip(items, res)):
    t = r['text']; prompt = tok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False, add_generation_prompt=True)
    g = tok.encode(t, add_special_tokens=False)
    if r['finish'] == 'length':
        ls = loop_start(t)
        if ls is None:
            nl.append((idx, g, random.randint(3000, len(g) - 1600), prompt)); continue
        lt = len(tok.encode(t[:ls], add_special_tokens=False))
        for s in (lt, lt + 4000, lt + 9000):
            if s + 1500 < len(g): miss.append((idx, g, s, prompt))
    elif r['finish'] == 'stop' and r['correct'] and len(g) > 2500:
        good.append((idx, g, random.randint(int(0.1 * len(g)), max(int(0.1 * len(g)), int(0.85 * len(g)) - 1500)), prompt))
print(len(good), len(miss), len(nl))
for c in random.sample(good, min(200, len(good))): add(*c[:3], 'good3', c[3])
for c in random.sample(miss, min(170, len(miss))): add(*c[:3], 'miss', c[3])
for c in random.sample(nl, min(30, len(nl))): add(*c[:3], 'nonloop_trunc', c[3])
json.dump(texts, open('read3_in.json', 'w')); json.dump(meta, open('read3_meta.json', 'w')); print(len(texts))
