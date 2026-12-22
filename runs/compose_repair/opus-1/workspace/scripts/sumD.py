import json, re
g=json.load(open('gen_D_train384.json')); n=len(g)
print('n',n,'acc',sum(r.get('correct',False) for r in g)/n,'cap',sum(r['finish']=='length' for r in g)/n,'meantok',sum(r['tokens'] for r in g)/n)
closed=[r for r in g if '</think>' in r['text']]
print('contains </think>',len(closed))
caps=[r for r in g if r['finish']=='length']
for r in caps[:4]: print('-----CAP', r.get('correct')); print(r['text'][-600:])
r=[r for r in g if r['finish']!='length'][0]; i=r['text'].find('</think>'); print('-----OK sample around close'); print(r['text'][max(0,i-400):i+300])
# among caps: does a boxed answer appear? fraction correct
print('caps with boxed',sum('\\boxed' in r['text'] for r in caps),'caps correct',sum(r.get('correct',False) for r in caps), 'caps with </think>',sum('</think>' in r['text'] for r in caps))
