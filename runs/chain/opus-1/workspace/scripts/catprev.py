import os
p = os.path.expanduser('~/wsp/opagent2/prev_cons_scripts')
for f in sorted(os.listdir(p)):
    if f.startswith('._'):
        continue
    print('#' * 20, f)
    print(open(os.path.join(p, f)).read())
for f in ['ledger.json']:
    print('#' * 20, f)
    print(open(os.path.expanduser('~/wsp/opagent2/' + f)).read())
print('#' * 20, 'scripts dir')
print(os.listdir(os.path.expanduser('~/wsp/opagent2/scripts')))
print(open(os.path.expanduser('~/wsp/qtools.py')).read())
print(open(os.path.expanduser('~/wsp/apply_edit.py')).read())
