import json, re
from collections import Counter
B = json.load(open(f'ev_scored_{TAG}.json'))
c = Counter()
for b in B:
    if b.get('mode') != 'cot': continue
    o = b['out']; k = o.rfind('Answer:')
    line = o[k:k + 60].split('\n')[0] if k >= 0 else '(none, %d chars, loop=%s)' % (len(o), 'yes' if len(set(o[-200:].split())) < 8 else 'no')
    c[(b['kind'], 'answer' if k >= 0 else 'noanswer', b['correct'])] += 1
    if b['kind'] in ('direct', 'twohop'): print(b['kind'], b.get('rel'), '| gold', b['gold'], '|', b['correct'], '|', line)
for k, v in sorted(c.items()): print(k, v)
