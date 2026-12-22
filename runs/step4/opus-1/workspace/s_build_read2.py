import json, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
items = json.load(open('setA.json')); res = json.load(open('gen_think2A.json'))
used = set(m['idx'] for m in json.load(open('read_meta.json')) if m['kind'] == 'loop')
def loop_start(t, L=60):
    for i in range(0, len(t) - L, 200):
        if t.count(t[i:i + L], i) >= 5: return i
    return None
random.seed(1)
texts = []; meta = []
def add(idx, gen_ids, s, kind, prompt):
    exc = gen_ids[s:s + 1500]
    texts.append(prompt + tok.decode(exc))
    meta.append({'idx': idx, 'kind': kind, 'start': s, 'prompt_len': len(tok.encode(prompt, add_special_tokens=False)), 'seen_before': sorted(set(gen_ids[:s]))})
cands = {'good_mid': [], 'wrong_stop': [], 'loop2': []}
for idx, (it, r) in enumerate(zip(items, res)):
    t = r['text']; prompt = tok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False, add_generation_prompt=True)
    g = tok.encode(t, add_special_tokens=False)
    if r['finish'] == 'stop' and len(g) > 3500:
        # mid/late excerpt; keep away from the final answer section (last 15%)
        s = random.randint(int(0.3 * len(g)), max(int(0.3 * len(g)), int(0.85 * len(g)) - 1500))
        cands['good_mid' if r['correct'] else 'wrong_stop'].append((idx, g, s, prompt))
    elif r['finish'] == 'length':
        ls = loop_start(t)
        if ls is None: continue
        lt = len(tok.encode(t[:ls], add_special_tokens=False))
        if idx in used:
            s = lt + 3000
            if s + 1500 < len(g): cands['loop2'].append((idx, g, s, prompt))
        else:
            cands['loop2'].append((idx, g, max(0, lt - 300), prompt))
for k, lim in (('good_mid', 170), ('wrong_stop', 70), ('loop2', 130)):
    print(k, len(cands[k]))
    for c in random.sample(cands[k], min(lim, len(cands[k]))): add(*c[:3], k, c[3])
json.dump(texts, open('read2_in.json', 'w')); json.dump(meta, open('read2_meta.json', 'w'))
print(len(texts))
