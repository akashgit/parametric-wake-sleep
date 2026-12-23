import json, re
B = json.load(open('ev_scored_E3.json'))
n = 0
for b in B:
    if b.get('mode') == 'cot' and b['kind'] in ('direct', 'twohop'):
        for mt in re.finditer(r' was born in ', b['out']):
            if n < 40:
                print(b['kind'], '| gold', b['gold'], '| subj', b.get('subj'), '|', repr(b['out'][max(0, mt.start() - 70):mt.end() + 30]))
                n += 1
