import json
from collections import Counter
from math_verify import parse, verify
items = json.load(open('setA.json')); res = json.load(open('gen_think2A.json')); base = json.load(open('gen_baseA.json'))
def boxes(t):
    out = []; i = 0
    while True:
        j = t.find('\\boxed{', i)
        if j < 0: break
        d = 0; k = j + 7; s = k
        while k < len(t):
            if t[k] == '{': d += 1
            elif t[k] == '}':
                if d == 0: break
                d -= 1
            k += 1
        out.append((j, t[s:k])); i = k
    return out
def ok(g, s):
    try: return bool(verify(parse(g), parse('$\\boxed{' + s + '}$')))
    except Exception: return False
def loop_start(t, L=60):
    # earliest char index from which the remainder is dominated by repeats: find first chunk that repeats >=5 times later
    for i in range(0, len(t) - L, 200):
        if t.count(t[i:i + L], i) >= 5: return i
    return None
tr = [(it, r, b) for it, r, b in zip(items, res, base) if r['finish'] == 'length']
c = Counter(); starts = []
for it, r, b in tr:
    t = r['text']; bx = boxes(t); ls = loop_start(t)
    starts.append(None if ls is None else round(ls / len(t), 2))
    first_ok = bool(bx) and ok(it['answer'], bx[0][1])
    c[('loop' if ls is not None else 'noloop', 'box' if bx else 'nobox', 'firstok' if first_ok else '-', 'base_ok' if b['correct'] else 'base_wrong')] += 1
for k, v in sorted(c.items()): print(k, v)
print('loop start rel pos', sorted(x for x in starts if x is not None))
# level of truncated
print(Counter(it['level'] for it, r, b in tr))
# 'stop' outputs: token stats
st = sorted(r['tokens'] for r in res if r['finish'] == 'stop'); print('stop tok quantiles', [st[int(q * len(st))] for q in (.1, .25, .5, .75, .9)])
# what does a finished output look like around the answer section: find thinking/answer boundary heuristically: last '\n\n' before last box
r = [r for r in res if r['finish'] == 'stop'][5]; print(repr(r['text'][-1500:]))
