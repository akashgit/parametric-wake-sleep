import json, re
from collections import defaultdict
def norm(s): return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
def hit(ans, text):
    a = norm(ans); t = norm(text)
    return any(t[i:i + len(a)] == a for i in range(len(t) - len(a) + 1))
def final_part(mode, text):
    if mode == "latent": return text.strip().split("\n")[0][:80]
    m = re.findall(r"Answer:\s*(.*)", text); return m[-1] if m else text.strip().split("\n")[-1]
meta = json.load(open('p1_meta.json')); out = json.load(open('gen_p1_doc.json'))
agg = defaultdict(list)
for it, o in zip(meta, out):
    c = hit(it['gold'], final_part(it['mode'], o['text'])); it['out'] = o['text']; it['correct'] = c
    agg[(it['kind'], it['rel'], it['mode'], it['q'].split()[0])].append(c)
    agg[(it['kind'], it['mode'])].append(c)
for k, v in sorted(agg.items()): print(k, len(v), round(sum(v) / len(v), 3))
json.dump(meta, open('p1_scored.json', 'w'))
for kind in ['reversal', 'twohop', 'direct']:
    ex = [it for it in meta if it['kind'] == kind and it['mode'] == 'cot']
    for it in ex[:3]: print('----', it['q'], '| gold', it['gold'], it['correct']); print(it['out'][:600])
ex = [it for it in meta if it['mode'] == 'latent']
for it in ex[:5] + ex[-50:-45]: print('====', it['q'], '| gold', it['gold'], it['correct'], '|', it['out'][:100])
