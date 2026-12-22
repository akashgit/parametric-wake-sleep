import json
F='/home/USER/wsp/final/'
for f in ['compose_think_math500.json','compose_math500.json','repD_think_math500.json','edit_think_math500.json']:
    j=json.load(open(F+f)); print('=====',f, j['summary'])
    if f.startswith('compose'):
        for s in j['samples'][:3]: print('---'); print(s[-700:])
