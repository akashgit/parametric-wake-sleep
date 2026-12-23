import os, json
print(open(os.path.expanduser('~/wsp/op/optools.py')).read())
print('#####')
print(open(os.path.expanduser('~/wsp/op/op_eval.py')).read())
print('#####')
d = os.path.expanduser('~/wsp/edits/cons_v6')
print(os.listdir(d))
print(open(os.path.join(d, 'config.json')).read()[:3000])
