import os, glob
for p in glob.glob(os.path.expanduser('~/wsp/**/*gsm*'), recursive=True)[:30]: print(p, os.path.getsize(p) if os.path.isfile(p) else 'dir')
for p in glob.glob(os.path.expanduser('~/wsp/practice/*'))[:30]: print(p)
print(open(os.path.expanduser('~/wsp/eval_math.py')).read()[:3000])
