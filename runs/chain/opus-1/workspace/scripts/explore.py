import os, glob
for d in ['.', os.path.expanduser('~/wsp/opagent2'), os.path.expanduser('~/wsp/opagent'), os.path.expanduser('~/wsp')]:
    print('==', d, os.path.abspath(d))
    try:
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            try:
                s = os.path.getsize(p) if os.path.isfile(p) else -1
            except Exception:
                s = -2
            print('  ', f, s)
    except Exception as e:
        print('ERR', e)
p = os.path.expanduser('~/wsp/opagent2/prev_cons_scripts')
if os.path.isdir(p):
    for f in sorted(os.listdir(p)):
        print('PREV', f, os.path.getsize(os.path.join(p, f)))
