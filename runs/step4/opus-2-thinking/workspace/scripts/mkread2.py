import json, numpy as np, random
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
TAG, OUT, NFIN, NLOOP = open('tag.txt').read().split()  # e.g. "A1 read2 80 150"
NFIN, NLOOP = int(NFIN), int(NLOOP)
res = json.load(open(f'gen_{TAG}.json')); items = json.load(open('set1.json'))
def onset_line(text):
    lines = text.split('\n'); n = len(lines); seen = {}; rep = np.zeros(n, bool)
    for i, l in enumerate(lines):
        s = l.strip()
        if s and s in seen and i - seen[s] <= 60: rep[i] = True
        if s: seen[s] = i
    nonrep = 0; walked = 0; start = None
    for i in range(n - 1, -1, -1):
        if not lines[i].strip(): continue
        walked += 1
        if not rep[i]:
            nonrep += 1
            if nonrep > 2 + 0.02 * walked: break
        else:
            start = i
    if start is None or walked < 20: return None
    # back off to the first repeated line's original occurrence region: onset = start
    return len('\n'.join(lines[:start]))
on = {}
for k, r in enumerate(res):
    if r['finish'] != 'length': continue
    c = onset_line(r['text'])
    if c is not None: on[k] = len(tok.encode(r['text'][:c]))
v = np.array(list(on.values()))
print('n', len(v), 'onset pct', np.percentile(v, [10, 25, 50, 75, 90]).astype(int), 'frac in [200,1800]', ((v >= 200) & (v <= 1800)).mean())
def prompt(i):
    return tok.apply_chat_template([{"role": "user", "content": items[i]['prompt']}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
texts, info = [], []
fin = [i for i, r in enumerate(res) if r['finish'] != 'length']
random.seed(0); random.shuffle(fin)
for i in fin[:NFIN]:
    texts.append(prompt(i) + res[i]['text']); info.append({'i': i, 'kind': 'fin'})
cand = [i for i, t in on.items() if 200 <= t <= 1800]
for i in cand[:NLOOP]:
    texts.append(prompt(i) + res[i]['text']); info.append({'i': i, 'kind': 'loop', 'onset': on[i]})
print(len(texts))
json.dump(texts, open(OUT + '_in.json', 'w')); json.dump(info, open(OUT + '_info.json', 'w'))
