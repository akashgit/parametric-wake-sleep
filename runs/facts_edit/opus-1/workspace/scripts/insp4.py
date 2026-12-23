import json, pickle
from collections import Counter
c = json.load(open('cot_ok.json')); print(len(c), c[0].keys()); print(c[0]); print(Counter((x['kind'], x['rel']) for x in c))
TM = pickle.load(open('turnmeta.pkl', 'rb'))
print(Counter((t['type'], t['ans'] is not None) for t in TM.values()))
ex = [t for t in TM.values() if t['type'] == 'direct_latent'][:2]
for t in ex: print(t['rel'], t['subj'], repr(t['ans']))
lb = pickle.load(open('lk_labels.pkl', 'rb')); rows = pickle.load(open('lk_rows.pkl', 'rb'))
print(Counter(l[1] for l in lb['lab'] if l), Counter((l[1], l[2] == 0) for l in lb['lab'] if l).most_common(6))
