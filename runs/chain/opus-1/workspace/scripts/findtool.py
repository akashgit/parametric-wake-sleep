import os, shutil, glob, sys
print(sys.executable, os.getcwd())
print('which opq2', shutil.which('opq2'))
for d in ['~/bin', '~/.local/bin', '/usr/local/bin']:
    d = os.path.expanduser(d)
    if os.path.isdir(d):
        print(d, [f for f in os.listdir(d) if 'op' in f or 'q' in f][:50])
for d in ['~/wsp/edits', '~/wsp/final', '~/wsp/compose', '~/wsp/op', '~/wsp/agent']:
    d = os.path.expanduser(d)
    try:
        print('==', d, sorted(os.listdir(d))[:80])
    except Exception as e:
        print('ERR', d, e)
for f in glob.glob(os.path.expanduser('~/wsp/op/*.py')) + glob.glob(os.path.expanduser('~/wsp/compose/*.py')):
    print('PY', f, os.path.getsize(f))
p = shutil.which('opq2')
if p:
    print(open(p).read()[:6000])
