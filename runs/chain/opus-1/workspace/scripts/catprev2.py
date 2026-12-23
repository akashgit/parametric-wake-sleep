import os, sys
p = os.path.expanduser('~/wsp/opagent2/prev_cons_scripts')
want = ['edit_v1.py', 'edit_v2.py', 'edit_v3.py', 'edit_v4.py', 'edit_v5.py', 'edit_v6.py', 'edit_inj1.py', 'edit_virt.py', 'b21.py', 'b18.py']
for f in want:
    print('#' * 20, f)
    print(open(os.path.join(p, f)).read())
