# Student (NO doc) single-turn versions of the teacher turns, split into two reads of <= 1024 texts.
import json, random
meta = json.load(open('r1_meta.json'))
items = []
for ti, mm in enumerate(meta):
    for k, t in enumerate(mm.get('turns', [])):
        s = f"<|im_start|>user\n{t['user']}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{t['asst']}<|im_end|>"
        items.append(dict(text=s, ti=ti, k=k, type=t['type']))
A = [x for x in items if x['type'] == 'direct_latent']
D = [x for x in items if x['type'] in ('reversal_latent', 'twohop_latent')]
Cc = [x for x in items if x['type'] in ('direct_cot', 'reversal_cot', 'twohop_cot')]
random.Random(0).shuffle(D)
part1 = A + D[:1024 - len(A)]
part2 = D[1024 - len(A):] + Cc
print(len(A), len(D), len(Cc), len(part1), len(part2))
assert len(part2) <= 1024
for name, part in (('r2a', part1), ('r2b', part2)):
    json.dump([x['text'] for x in part], open(f'{name}.json', 'w'))
    json.dump([{k: v for k, v in x.items() if k != 'text'} for x in part], open(f'{name}_meta.json', 'w'))
