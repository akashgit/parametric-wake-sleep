import json
from collections import Counter
A = json.load(open('ev_scored_E2.json')); B = json.load(open('ev_scored_E3.json'))
for a, b in zip(A, B):
    if a['kind'] in ('twohop', 'reversal') and a.get('mode') == 'latent' and (a['correct'] or b['correct']):
        print(a['kind'], a['rel'] if 'rel' in a else '', a['covered'], '|', a['q'][:60], '| gold', a['gold'], '| E2', a['correct'], repr(a['out'][:60]), '| E3', b['correct'], repr(b['out'][:60]))
c = Counter()
for b in B:
    if '<think>' in b['out'] or '</think>' in b['out']: c[(b['kind'], b.get('mode'), b.get('covered'))] += 1
print('E3 think-tag outputs by kind', c)
c = Counter()
for a in A:
    if '<think>' in a['out'] or '</think>' in a['out']: c[(a['kind'], a.get('mode'), a.get('covered'))] += 1
print('E2 think-tag outputs by kind', c)
# CoT: how often does the student write a doc-template sentence, and what follows
import re
pats = [' was born in ', ' was mentored by ', ' works as a ', ' is a city in ']
cnt = Counter()
for b in B:
    if b.get('mode') == 'cot':
        for p in pats:
            for mt in re.finditer(re.escape(p), b['out']):
                nxt = b['out'][mt.end():mt.end() + 2]
                cnt[(p.strip(), 'bold' if nxt.startswith('**') else 'quote' if nxt.startswith('"') else 'plain')] += 1
print('template sentences in E3 CoT outputs', cnt)
print('CoT outputs with an Answer: line', sum(1 for b in B if b.get('mode') == 'cot' and 'Answer:' in b['out']), 'of', sum(1 for b in B if b.get('mode') == 'cot'))
